#!/usr/bin/env python3
"""Measure token usage and tool calls from a Claude Code session transcript (JSONL).

Usage:
  python3 session_usage.py <session.jsonl> [--subagents]
  python3 session_usage.py --find <session-id> [--root ~/.claude/projects] [--subagents]

Prints one JSON object in the same shape as the explain-usage skill, plus models and times:
  {"requests": n, "tokens": {"input", "cacheWrite", "cacheRead", "output"},
   "groups": [{"group": "<tool>", "calls": n}], "models": [...], "start": ts, "end": ts,
   "source": "<path>"}

Claude Code writes one line per content block of an assistant message, each repeating the
message's usage; usage is therefore counted once per message id, tool calls once per id.
--subagents adds transcripts under <session-dir>/<session-id>/subagents/ when present.
Exit codes: 0 ok, 1 transcript not found or unreadable. Nothing is estimated.
"""
import glob
import json
import os
import re
import sys

FIELDS = (("input", "input_tokens"), ("cacheWrite", "cache_creation_input_tokens"),
          ("cacheRead", "cache_read_input_tokens"), ("output", "output_tokens"))


def find(session_id, root):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", session_id or ""):
        return None
    hits = glob.glob(os.path.join(os.path.expanduser(root), "*", f"{glob.escape(session_id)}.jsonl"))
    return sorted(hits)[0] if hits else None


def subagent_files(path):
    base = os.path.splitext(path)[0]
    return sorted(glob.glob(os.path.join(base, "subagents", "*.jsonl")))


def measure(paths):
    tokens = {k: 0 for k, _ in FIELDS}
    seen_msg, seen_tool, calls, models = set(), set(), {}, set()
    start = end = None
    requests = 0
    for path in paths:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(entry, dict):
                    continue
                ts = entry.get("timestamp")
                if isinstance(ts, str):
                    start = ts if start is None or ts < start else start
                    end = ts if end is None or ts > end else end
                msg = entry.get("message")
                if not isinstance(msg, dict) or msg.get("role") != "assistant":
                    continue
                model = msg.get("model")
                if isinstance(model, str) and model.startswith("<"):
                    continue  # synthetic message written by the client, not a model request
                mid = msg.get("id") or entry.get("requestId") or entry.get("uuid")
                usage = msg.get("usage")
                if isinstance(usage, dict) and mid not in seen_msg:
                    seen_msg.add(mid)
                    requests += 1
                    for key, src in FIELDS:
                        val = usage.get(src)
                        if isinstance(val, int) and not isinstance(val, bool) and val > 0:
                            tokens[key] += val
                    if isinstance(model, str):
                        models.add(model)
                for block in msg.get("content") or []:
                    if isinstance(block, dict) and block.get("type") == "tool_use":
                        tid = block.get("id")
                        if tid in seen_tool:
                            continue
                        seen_tool.add(tid)
                        name = str(block.get("name") or "unknown")
                        calls[name] = calls.get(name, 0) + 1
    groups = [{"group": g, "calls": n} for g, n in sorted(calls.items(), key=lambda x: (-x[1], x[0]))]
    return {"requests": requests, "tokens": tokens, "groups": groups, "models": sorted(models),
            "start": start, "end": end, "source": paths[0]}


def main(argv):
    with_sub = "--subagents" in argv
    argv = [a for a in argv if a != "--subagents"]
    root = "~/.claude/projects"
    if "--root" in argv:
        i = argv.index("--root")
        root = argv[i + 1] if i + 1 < len(argv) else root
        argv = argv[:i] + argv[i + 2:]
    if argv[:1] == ["--find"]:
        path = find(argv[1], root) if len(argv) > 1 else None
    else:
        path = argv[0] if argv else None
    if not path or not os.path.isfile(path):
        print("error: transcript not found", file=sys.stderr)
        return 1
    paths = [path] + (subagent_files(path) if with_sub else [])
    try:
        print(json.dumps(measure(paths), ensure_ascii=False))
    except OSError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
