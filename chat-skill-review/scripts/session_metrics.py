#!/usr/bin/env python3
"""chat-skill-review - session metrics (cost, tokens, tool calls).

Reads the session transcript file that Claude Code and Claude Code-based agent
runtimes (including Cowork) write per session - the same JSONL mechanism the
CLI itself uses - and computes token totals and cost from it. No assumption
about organisation, customer or file layout beyond that one convention and
whatever extra search paths are supplied via config.

Honest limits (see SKILL.md, Step 4):
- Cost is a SESSION TOTAL, not attributable to a single action. Cache-read
  grows across the whole session, not per turn.
- If no transcript file is found, nothing is estimated. The script exits with
  an error rather than inventing a number.

Usage:
    python3 session_metrics.py --session-id <ID> [--pricing pricing.json] [--fx 0.90]
    python3 session_metrics.py --list
    python3 session_metrics.py --today
"""
import argparse
import glob
import json
import os
import sys
from datetime import datetime, timezone

DEFAULT_PRICING = {
    # USD per 1 million tokens. Override with --pricing, or supply your own
    # file (see references/pricing-example.json in the skill's parent README).
    "claude-opus-4": {"input": 15.0, "cache_write": 18.75, "cache_read": 1.5, "output": 75.0},
    "claude-sonnet-5": {"input": 3.0, "cache_write": 3.75, "cache_read": 0.3, "output": 15.0},
    "claude-haiku-4": {"input": 0.8, "cache_write": 1.0, "cache_read": 0.08, "output": 4.0},
}

DEFAULT_JSONL_GLOBS = [
    os.path.expanduser("~/.claude/projects/*/*.jsonl"),
    "/sessions/*/mnt/.claude/projects/*/*.jsonl",
]


def find_projects_roots(extra_globs=None):
    globs = list(DEFAULT_JSONL_GLOBS)
    if extra_globs:
        globs.extend(extra_globs)
    found = []
    for pattern in globs:
        found.extend(glob.glob(pattern))
    return sorted(set(found))


def find_jsonl_for_session(session_id, extra_globs=None):
    for path in find_projects_roots(extra_globs):
        if session_id in os.path.basename(path):
            return path
    return None


def find_subagent_jsonls(session_path):
    """Subagent transcripts typically live under
    <session-dir>/subagents/agent-*.jsonl - an optional extra find, not an
    error if absent (most sessions have no subagents)."""
    sub_dir = os.path.join(os.path.dirname(session_path), "subagents")
    if not os.path.isdir(sub_dir):
        return []
    return sorted(glob.glob(os.path.join(sub_dir, "agent-*.jsonl")))


def _model_key(model_name):
    if not model_name:
        return None
    m = model_name.lower()
    if "opus" in m:
        return "claude-opus-4"
    if "sonnet" in m:
        return "claude-sonnet-5"
    if "haiku" in m:
        return "claude-haiku-4"
    return None


def parse_session(jsonl_path, pricing):
    totals = {"input_fresh": 0, "cache_write": 0, "cache_read": 0, "output": 0}
    tool_calls = {}
    models_used = set()
    first_ts = None
    last_ts = None

    with open(jsonl_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue

            ts = entry.get("timestamp")
            if ts:
                if first_ts is None:
                    first_ts = ts
                last_ts = ts

            message = entry.get("message") or {}
            usage = message.get("usage")
            if usage:
                totals["input_fresh"] += usage.get("input_tokens", 0) or 0
                totals["cache_write"] += usage.get("cache_creation_input_tokens", 0) or 0
                totals["cache_read"] += usage.get("cache_read_input_tokens", 0) or 0
                totals["output"] += usage.get("output_tokens", 0) or 0

            model = message.get("model")
            if model:
                models_used.add(model)

            for block in message.get("content", []) or []:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    name = block.get("name", "unknown")
                    tool_calls[name] = tool_calls.get(name, 0) + 1

    primary_model = None
    for candidate in ("opus", "sonnet", "haiku"):
        for m in models_used:
            if candidate in m.lower():
                primary_model = m
                break
        if primary_model:
            break
    if not primary_model and models_used:
        primary_model = sorted(models_used)[0]

    key = _model_key(primary_model) or "claude-sonnet-5"
    rates = pricing.get(key, DEFAULT_PRICING["claude-sonnet-5"])

    cost = {
        "input_fresh_usd": totals["input_fresh"] / 1_000_000 * rates["input"],
        "cache_write_usd": totals["cache_write"] / 1_000_000 * rates["cache_write"],
        "cache_read_usd": totals["cache_read"] / 1_000_000 * rates["cache_read"],
        "output_usd": totals["output"] / 1_000_000 * rates["output"],
    }
    cost["total_usd"] = sum(cost.values())

    return {
        "jsonl_path": jsonl_path,
        "first_ts": first_ts,
        "last_ts": last_ts,
        "tokens": totals,
        "cost": cost,
        "tool_calls": tool_calls,
        "tool_call_total": sum(tool_calls.values()),
        "models_used": sorted(models_used),
        "primary_model": primary_model,
    }


def cost_breakdown(cost):
    total = cost["total_usd"] or 1e-9
    parts = {
        "cache_read": cost["cache_read_usd"],
        "cache_write": cost["cache_write_usd"],
        "output": cost["output_usd"],
        "input_fresh": cost["input_fresh_usd"],
    }
    dominant = max(parts, key=parts.get)
    return {
        "dominant_driver": dominant,
        "dominant_pct": round(parts[dominant] / total * 100),
        "parts_usd": parts,
    }


def optimization_hint(tokens, tool_call_total):
    """Thresholds are deliberately conservative defaults - override via
    config.yaml (a future `cost.thresholds` block) if they do not fit."""
    cache_read = tokens.get("cache_read", 0)
    total_ctx = sum(tokens.values()) or 1
    if cache_read > 15_000_000 or (cache_read / total_ctx) > 0.80:
        return ("Cost is dominated by cache-read (session-wide context re-read on "
                "every turn). Levers: trim large instruction files, split unrelated "
                "follow-up topics into a fresh session, batch independent tool "
                "calls into fewer turns.")
    if tool_call_total > 50:
        return "Many individual turns - batching independent tool calls reduces repeated context reads."
    if tokens.get("output", 0) > 100_000:
        return "High output volume - check for unnecessary full rewrites versus targeted edits."
    return "No unusual cost pattern."


def load_pricing(path):
    if not path:
        return DEFAULT_PRICING
    if not os.path.exists(path):
        print(json.dumps({
            "error": "pricing file not found",
            "path": path,
        }))
        sys.exit(1)
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({
            "error": "could not read pricing file",
            "path": path,
            "detail": str(exc),
        }))
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--session-id")
    ap.add_argument("--pricing", help="path to a custom pricing.json")
    ap.add_argument("--fx", type=float, default=None, help="USD-to-local-currency rate")
    ap.add_argument("--currency", default="USD",
                     help="ISO code to label the report with; has no effect on the "
                          "figures themselves unless --fx is also given, since pricing "
                          "is USD-per-token")
    ap.add_argument("--extra-glob", action="append", default=[],
                     help="extra JSONL glob pattern (repeatable)")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--today", action="store_true")
    args = ap.parse_args()

    if args.list or args.today:
        paths = find_projects_roots(args.extra_glob)
        if args.today:
            today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            paths = [p for p in paths if today in datetime.fromtimestamp(
                os.path.getmtime(p), tz=timezone.utc).strftime("%Y-%m-%d")]
        print(json.dumps(paths, indent=2))
        return

    if not args.session_id:
        print(json.dumps({"error": "session-id is required (or use --list/--today)"}))
        sys.exit(1)

    jsonl_path = find_jsonl_for_session(args.session_id, args.extra_glob)
    if not jsonl_path:
        print(json.dumps({
            "error": "no transcript file found for this session id",
            "session_id": args.session_id,
            "note": "not estimating a cost - the session may log on a different "
                    "host/path, or this runtime does not log one at all.",
        }))
        sys.exit(1)

    pricing = load_pricing(args.pricing)
    result = parse_session(jsonl_path, pricing)

    sub_paths = find_subagent_jsonls(jsonl_path)
    subagents = [parse_session(p, pricing) for p in sub_paths]
    subagent_total_usd = sum(s["cost"]["total_usd"] for s in subagents)

    fx = args.fx
    total_usd = result["cost"]["total_usd"] + subagent_total_usd

    # Pricing above is USD-per-token, so main_session_usd/subagents_usd/total_usd
    # are always USD. Only total_local, once an --fx rate is applied, is in
    # args.currency - labelling the USD fields with a non-USD currency code
    # without a conversion would silently mislabel the numbers.
    report_currency = args.currency
    if fx is None and args.currency.upper() != "USD":
        print(
            f"warning: --currency {args.currency} requested without --fx, "
            "so there is nothing to convert; reporting in USD instead of "
            "mislabeling the USD figures",
            file=sys.stderr,
        )
        report_currency = "USD"

    output = {
        "session_id": args.session_id,
        "jsonl_path": jsonl_path,
        "first_ts": result["first_ts"],
        "last_ts": result["last_ts"],
        "primary_model": result["primary_model"],
        "models_used": result["models_used"],
        "tokens": result["tokens"],
        "tool_calls": result["tool_calls"],
        "tool_call_total": result["tool_call_total"],
        "cost": {
            "main_session_usd": round(result["cost"]["total_usd"], 4),
            "subagents_usd": round(subagent_total_usd, 4),
            "total_usd": round(total_usd, 4),
            "currency": report_currency,
            "total_local": round(total_usd * fx, 4) if fx else None,
            "fx_rate_used": fx,
            "cost_scope": "session",
        },
        "cost_breakdown": cost_breakdown(result["cost"]),
        "optimization_hint": optimization_hint(result["tokens"], result["tool_call_total"]),
        "subagent_count": len(subagents),
    }
    print(json.dumps(output, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
