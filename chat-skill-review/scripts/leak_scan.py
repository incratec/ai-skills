#!/usr/bin/env python3
"""Mechanical leak scan for chat-skill-review output.

Flags the categories a regular expression can actually recognise: absolute paths,
email addresses, long identifiers, internal-looking hostnames, credential-shaped
strings and ticket references.

It does NOT recognise organisation or person names. That is the semantic pass and
it stays with the agent, guided by references/privacy-checklist.md. A clean exit
code from this script means "no mechanical finding", not "safe to publish".

Standard library only, so it runs anywhere Python does.

Usage:
    python leak_scan.py --input draft.md
    python leak_scan.py --input draft.md --config ../config.yaml --redact -o clean.md
    cat draft.md | python leak_scan.py --json

Exit codes: 0 = no findings, 1 = findings, 2 = usage or input error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration loading
# ---------------------------------------------------------------------------

DEFAULTS = {
    "redaction_style": "placeholder",
    "extra_patterns": [],
    "allow_public_tool_names": True,
}


def _parse_minimal_yaml(text: str) -> dict:
    """Parse the flat, indentation-based subset used by config.yaml.

    Supports nested mappings, scalar values, inline empty collections and
    lists of scalars. Enough for this file, and it avoids a dependency.
    """
    root: dict = {}
    # Each frame: (indent, container, parent_container, key_in_parent)
    stack: list = [(-1, root, None, None)]

    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        line = raw.strip()

        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        frame_indent, container, parent, parent_key = stack[-1]

        if line.startswith("- "):
            value = _coerce(line[2:].strip())
            # A placeholder mapping becomes a list as soon as items appear.
            if isinstance(container, dict) and not container and parent is not None:
                container = []
                parent[parent_key] = container
                stack[-1] = (frame_indent, container, parent, parent_key)
            if isinstance(container, list):
                container.append(value)
            continue

        if ":" not in line or not isinstance(container, dict):
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.split(" #")[0].strip()

        if value in ("", "|", ">"):
            child: dict = {}
            container[key] = child
            stack.append((indent, child, container, key))
        elif value == "{}":
            container[key] = {}
        elif value == "[]":
            container[key] = []
        else:
            container[key] = _coerce(value)

    return root


def _coerce(value: str):
    value = value.strip().strip("'\"")
    low = value.lower()
    if low in ("true", "yes"):
        return True
    if low in ("false", "no"):
        return False
    if re.fullmatch(r"-?\d+", value):
        return int(value)
    return value


def load_privacy_config(path: Path | None) -> dict:
    cfg = dict(DEFAULTS)
    if path is None:
        return cfg
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"warning: could not read config ({exc}), using defaults", file=sys.stderr)
        return cfg

    parsed = None
    try:
        import yaml  # type: ignore

        parsed = yaml.safe_load(text) or {}
    except Exception:
        parsed = _parse_minimal_yaml(text)

    privacy = (parsed or {}).get("privacy") or {}
    if isinstance(privacy, dict):
        for key in DEFAULTS:
            if key in privacy and privacy[key] not in ("", None, {}):
                cfg[key] = privacy[key]
    if not isinstance(cfg["extra_patterns"], list):
        cfg["extra_patterns"] = []
    return cfg


# ---------------------------------------------------------------------------
# Detection rules
# ---------------------------------------------------------------------------

# Acronym-plus-number shapes that look like ticket keys but are not.
TICKET_EXCLUSIONS = {
    "UTF", "ISO", "RFC", "SHA", "MD", "AES", "RSA", "HTTP", "IPV",
    "CVE", "ECMA", "ANSI", "PEP", "GPT", "API", "TLS", "SSL", "PDF",
}

RULES = [
    (
        "credential",
        re.compile(
            r"(?:\b(?:sk|pk|rk)-[A-Za-z0-9_\-]{16,}"
            r"|\bgh[pousr]_[A-Za-z0-9]{20,}"
            r"|\bAKIA[0-9A-Z]{16}\b"
            r"|\bxox[baprs]-[A-Za-z0-9\-]{10,}"
            r"|[Bb]earer\s+[A-Za-z0-9._\-]{20,}"
            r"|-----BEGIN[A-Z ]*PRIVATE KEY-----)"
        ),
        None,  # removed entirely, never partially masked
    ),
    (
        "email",
        re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"),
        "[EMAIL]",
    ),
    (
        "absolute_path",
        re.compile(
            r"(?:/(?:Users|home|mnt|srv|opt|var|media|root)/[^\s'\"()\[\],;:]+"
            r"|\b[A-Za-z]:\\\\[^\s'\"()\[\],;]+"
            r"|\b[A-Za-z]:\\[^\s'\"()\[\],;]+)"
        ),
        "[PATH]",
    ),
    (
        "internal_url",
        re.compile(
            r"\bhttps?://[^\s'\"<>)]*(?:intranet|internal|corp|sharepoint|\.local\b"
            r"|localhost|\.lan\b|\.internal\b)[^\s'\"<>)]*",
            re.IGNORECASE,
        ),
        "[INTERNAL_URL]",
    ),
    (
        "uuid",
        re.compile(
            r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
            r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"
        ),
        "[ID]",
    ),
    (
        "long_identifier",
        re.compile(r"\b\d{9,}\b"),
        "[ID]",
    ),
    (
        "ticket_reference",
        re.compile(r"\b([A-Z][A-Z0-9]{1,9})-\d{1,6}\b"),
        "[TICKET]",
    ),
]

SEVERITY = {
    "credential": "critical",
    "email": "high",
    "internal_url": "high",
    "absolute_path": "medium",
    "uuid": "medium",
    "long_identifier": "low",
    "ticket_reference": "low",
    "custom": "medium",
}


def _keep(category: str, match: re.Match) -> bool:
    """Filter known false positives."""
    if category == "ticket_reference":
        return match.group(1).upper() not in TICKET_EXCLUSIONS
    return True


def scan(text: str, extra_patterns: list[str]) -> list[dict]:
    findings: list[dict] = []
    rules = list(RULES)
    for raw in extra_patterns:
        try:
            rules.append(("custom", re.compile(raw), "[REDACTED]"))
        except re.error as exc:
            print(f"warning: skipping invalid extra pattern {raw!r}: {exc}", file=sys.stderr)

    for lineno, line in enumerate(text.splitlines(), start=1):
        for category, pattern, placeholder in rules:
            for match in pattern.finditer(line):
                if not _keep(category, match):
                    continue
                findings.append(
                    {
                        "line": lineno,
                        "category": category,
                        "severity": SEVERITY.get(category, "medium"),
                        "match": match.group(0),
                        "replacement": placeholder,
                    }
                )
    return findings


def redact(text: str, extra_patterns: list[str], style: str) -> str:
    rules = list(RULES)
    for raw in extra_patterns:
        try:
            rules.append(("custom", re.compile(raw), "[REDACTED]"))
        except re.error:
            continue

    for category, pattern, placeholder in rules:
        if placeholder is None or style == "remove":
            replacement = ""
        else:
            replacement = placeholder

        def _sub(match: re.Match, cat=category, rep=replacement) -> str:
            return match.group(0) if not _keep(cat, match) else rep

        text = pattern.sub(_sub, text)
    return text


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--input", "-i", help="file to scan, default stdin")
    parser.add_argument("--config", "-c", help="path to config.yaml")
    parser.add_argument("--redact", action="store_true", help="emit redacted text")
    parser.add_argument("--output", "-o", help="write redacted text here")
    parser.add_argument("--json", action="store_true", help="machine readable report")
    args = parser.parse_args(argv)

    if args.input:
        try:
            text = Path(args.input).read_text(encoding="utf-8")
        except OSError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    else:
        text = sys.stdin.read()

    cfg = load_privacy_config(Path(args.config) if args.config else None)
    findings = scan(text, cfg["extra_patterns"])

    if args.redact:
        cleaned = redact(text, cfg["extra_patterns"], cfg["redaction_style"])
        if args.output:
            Path(args.output).write_text(cleaned, encoding="utf-8")
        else:
            sys.stdout.write(cleaned)

    if args.json:
        report = {"findings": findings, "count": len(findings)}
        # Stdout, so `cat draft.md | leak_scan.py --json` pipes cleanly, as the
        # usage example above promises. The one exception: if --redact is also
        # set without --output, the redacted text already went to stdout, so
        # the report goes to stderr instead rather than being interleaved
        # with it on the same stream.
        json_stream = sys.stderr if (args.redact and not args.output) else sys.stdout
        print(json.dumps(report, indent=2, ensure_ascii=False), file=json_stream)
    elif not args.redact:
        if not findings:
            print("no mechanical findings")
            print("reminder: names and client references need the semantic pass")
        else:
            print(f"{len(findings)} finding(s)")
            for item in findings:
                print(
                    f"  line {item['line']:>4}  {item['severity']:<8} "
                    f"{item['category']:<18} {item['match']}"
                )
            if any(f["category"] == "credential" for f in findings):
                print(
                    "\ncredential-shaped string found. Remove it entirely and tell the "
                    "user, so a real credential can be rotated."
                )

    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
