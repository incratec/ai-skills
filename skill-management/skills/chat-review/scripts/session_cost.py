#!/usr/bin/env python3
"""Session cost from measured usage and a user-supplied price file.

Usage:
  python3 session_cost.py <usage.json> --pricing <prices.json> [--model <id> ...]   # models default to usage["models"]
  python3 session_cost.py <usage.json>            # no price file: tokens and footer only

<usage.json> is the object from the explain-usage skill or from session_usage.py.
Price file (all rates per million tokens, in the file's "currency"):
  {"currency": "USD",
   "fx": {"currency": "CHF", "rate": 0.80, "date": "2026-12-01"},   # optional conversion
   "models": {"<model-id>": {"input": 3.0, "cache_write": 3.75, "cache_read": 0.3, "output": 15.0}}}
A model id matches an exact key, otherwise the longest key it starts with.
Several models: the session total is not split by model, so each token type uses the highest
rate of all models and the result is marked as an upper bound ("estimate": "upper_bound").
Prints JSON with tokens, cost, tool calls and a ready footer. Exit codes: 0 ok, 2 input error.
"""
import argparse
import json
import sys

KINDS = (("input", "input"), ("cacheWrite", "cache_write"), ("cacheRead", "cache_read"), ("output", "output"))


class InputError(Exception):
    pass


def _tokens(usage):
    tok = usage.get("tokens") if isinstance(usage, dict) else None
    if not isinstance(tok, dict):
        raise InputError("usage.tokens missing")
    out = {}
    for key, _ in KINDS:
        v = tok.get(key)
        if not isinstance(v, int) or isinstance(v, bool) or v < 0:
            raise InputError(f"usage.tokens.{key}: integer >= 0 expected")
        out[key] = v
    return out


def _rates(prices, model):
    if not isinstance(prices, dict):
        raise InputError("price file: JSON object expected")
    table = prices.get("models")
    if not isinstance(table, dict):
        raise InputError("prices.models missing")
    key = model if model in table else max((k for k in table if model.startswith(k)), key=len, default=None)
    if key is None:
        raise InputError(f"model not in price file: {model}")
    r = table[key]
    if not isinstance(r, dict):
        raise InputError(f"prices.models.{key}: JSON object expected")
    for _, name in KINDS:
        if isinstance(r.get(name), bool) or not isinstance(r.get(name), (int, float)) or r[name] < 0:
            raise InputError(f"prices.models.{key}.{name}: number >= 0 expected")
    return r


def _tool_calls(usage):
    calls = {}
    for g in usage.get("groups") or []:
        if isinstance(g, dict) and isinstance(g.get("calls"), int) and g["calls"] > 0:
            calls[str(g.get("group"))] = g["calls"]
    return calls


def _millions(n):
    return f"{n / 1_000_000:.1f}M"


def compute(usage, prices=None, models=()):
    tokens = _tokens(usage)
    calls = _tool_calls(usage)
    total_tokens = sum(tokens.values())
    result = {"tokens": tokens, "total_tokens": total_tokens, "tool_calls": calls,
              "tool_call_total": sum(calls.values()), "cost": None}
    driver = max(tokens, key=tokens.get) if total_tokens else None
    result["driver"] = driver
    result["driver_share"] = round(tokens[driver] / total_tokens, 3) if driver else None
    if prices is None:
        result["footer"] = f"{_millions(total_tokens)} tokens · {result['tool_call_total']} tool calls"
        return result
    models = sorted(set(models or usage.get("models") or []))
    if not models:
        raise InputError("no model id: pass --model or use usage with a models list")
    rates = [_rates(prices, m) for m in models]
    amount = sum(tokens[k] * max(r[n] for r in rates) / 1_000_000 for k, n in KINDS)
    currency = prices.get("currency") or "USD"
    fx = prices.get("fx")
    if isinstance(fx, dict) and fx.get("currency"):
        rate = fx.get("rate")
        if isinstance(rate, bool) or not isinstance(rate, (int, float)) or rate <= 0:
            raise InputError("prices.fx.rate: number > 0 expected")
        amount, currency = amount * rate, str(fx["currency"])
    upper = len(models) > 1
    result["cost"] = {"amount": round(amount, 2), "currency": currency, "models": models,
                      "estimate": "upper_bound" if upper else "measured",
                      "fx_date": fx.get("date") if isinstance(fx, dict) else None}
    shown = f"{'up to ' if upper else ''}{currency} {amount:.2f}"
    result["footer"] = f"Cost {shown} · {result['tool_call_total']} tool calls"
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description="Session cost from measured usage.")
    ap.add_argument("usage")
    ap.add_argument("--pricing")
    ap.add_argument("--model", action="append", default=[])
    a = ap.parse_args(argv)
    try:
        with open(a.usage, encoding="utf-8") as fh:
            usage = json.load(fh)
        prices = None
        if a.pricing:
            with open(a.pricing, encoding="utf-8") as fh:
                prices = json.load(fh)
        out = compute(usage, prices, a.model)
    except (InputError, OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
