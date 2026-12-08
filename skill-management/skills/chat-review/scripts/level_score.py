#!/usr/bin/env python3
"""Compute the level line of a chat-review card.

Usage: python3 level_score.py <input.json|-> [--lang en|de]
Prints the card's "level" object as JSON.

Input (every criterion optional; a missing or null criterion is skipped, never estimated):
{
  "cost": {"amount": 3.1, "median": 4.0},           # session cost vs. median of earlier sessions (null: skipped)
  "errors": 1,                                      # corrections caused by missing input from the user
  "potential": 2,                                   # missing coaching levers
  "actions": {"results": 6, "messages": 4},         # finished results per user message
  "skills": {"used": 2, "own_proposal": false},     # skills used, user proposed a skill
  "levels": [["🥚", "AI Egg"], ...]                 # optional override, exactly 5 entries
}
Each criterion scores 0 to 4. Points are scaled to 20; levels 2 to 5 start at 5, 9, 13, 17.
Exit codes: 0 ok, 1 invalid input.
"""
import json
import sys

ORDER = ("cost", "errors", "potential", "actions", "skills")
THRESHOLDS = (5, 9, 13, 17)
TEXT = {
    "en": {
        "levels": [["🥚", "AI Egg"], ["🐣", "Prompt Chick"], ["🛠️", "Workflow Tinkerer"],
                   ["🚀", "Agent Pilot"], ["🧠", "AI Brain"]],
        "tips": {  # one action, verb first, at most 70 characters
            "cost": "Start a new chat for a new topic, it keeps the cost down.",
            "errors": "Give names, dates and numbers in the first request.",
            "potential": "Say what you need the result for, e.g. for a proposal.",
            "actions": "Ask for a finished file at the end, not just an answer.",
            "skills": "Ask first: is there a ready-made skill for this?",
        },
        "strengths": {
            "cost": "cheaper than usual", "errors": "no corrections needed",
            "potential": "clear, complete request", "actions": "many finished results",
            "skills": "ready-made skills used",
        },
        "praise": "All green, keep it up.",
    },
    "de": {
        "levels": [["🥚", "KI-Ei"], ["🐣", "Prompt-Küken"], ["🛠️", "Workflow-Bastler"],
                   ["🚀", "Agenten-Pilot"], ["🧠", "AI-Brain"]],
        "tips": {
            "cost": "Starte für ein neues Thema einen neuen Chat, das spart Kosten.",
            "errors": "Gib Namen, Daten und Zahlen gleich im ersten Auftrag mit.",
            "potential": "Schreib dazu, wofür du das Ergebnis brauchst, z.B. für die Offerte.",
            "actions": "Bitte am Schluss um eine fertige Datei statt nur um eine Antwort.",
            "skills": "Frag zuerst: Gibt es dafür einen fertigen Ablauf (Skill)?",
        },
        "strengths": {
            "cost": "günstiger als sonst", "errors": "keine Korrekturen nötig",
            "potential": "Auftrag klar und vollständig", "actions": "viele fertige Ergebnisse",
            "skills": "fertige Abläufe genutzt",
        },
        "praise": "Alles im grünen Bereich, weiter so.",
    },
}


class InputError(ValueError):
    pass


def _num(x, field):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or x < 0:
        raise InputError(f"{field}: number >= 0 expected")
    return x


def _count_down(n):
    """0 -> 4, 1 -> 3, 2 -> 2, 3 -> 1, 4 or more -> 0."""
    return max(0, 4 - int(n))


def criteria(e):
    """List of (criterion, points) for every measurable criterion, in ORDER."""
    if not isinstance(e, dict):
        raise InputError("input: JSON object expected")
    out = []
    for key in ("cost", "actions", "skills"):
        if e.get(key) is not None and not isinstance(e[key], dict):
            raise InputError(f"{key}: JSON object expected")
    c = e.get("cost")
    if c is not None and c.get("median") is not None:
        amount, median = _num(c.get("amount"), "cost.amount"), _num(c.get("median"), "cost.median")
        if median > 0:
            q = amount / median
            out.append(("cost", 4 if q <= 0.5 else 3 if q <= 1 else 2 if q <= 1.5 else 1 if q <= 2 else 0))
    if e.get("errors") is not None:
        out.append(("errors", _count_down(_num(e["errors"], "errors"))))
    if e.get("potential") is not None:
        out.append(("potential", _count_down(_num(e["potential"], "potential"))))
    a = e.get("actions")
    if a is not None:
        res, msgs = _num(a.get("results"), "actions.results"), _num(a.get("messages"), "actions.messages")
        q = res / msgs if msgs else 0
        out.append(("actions", 4 if q >= 2 else 3 if q >= 1 else 2 if q >= 0.5 else 1 if q >= 0.25 else 0))
    s = e.get("skills")
    if s is not None:
        p = min(3, int(_num(s.get("used"), "skills.used"))) + (1 if s.get("own_proposal") is True else 0)
        out.append(("skills", min(4, p)))
    return out


def score(e, lang="en"):
    if lang not in TEXT:
        raise InputError("lang: 'en' or 'de'")
    txt = TEXT[lang]
    found = criteria(e)
    if not found:
        raise InputError("no measurable criterion")
    levels = txt["levels"] if e.get("levels") is None else e["levels"]
    if not (isinstance(levels, list) and len(levels) == 5
            and all(isinstance(x, list) and len(x) == 2 and all(isinstance(y, str) for y in x) for x in levels)):
        raise InputError("levels: exactly 5 [emoji, name] pairs expected")
    points = round(sum(p for _, p in found) / (4 * len(found)) * 20)
    level = 1 + sum(1 for t in THRESHOLDS if points >= t)
    best = max(found, key=lambda x: x[1])   # ties: first in ORDER
    worst = min(found, key=lambda x: x[1])
    emoji, name = levels[level - 1]
    out = {"emoji": emoji, "name": name, "level": level, "points": points, "max": 20,
           "criteria": [{"name": n, "points": p} for n, p in found],
           "tip": txt["praise"] if worst[1] == 4 else txt["tips"][worst[0]]}
    if best[1] == 4 and worst[1] < 4:  # a strength claims full points
        out["strength"] = txt["strengths"][best[0]]
    return out


def main(argv):
    lang = "en"
    if "--lang" in argv:
        i = argv.index("--lang")
        lang = argv[i + 1] if i + 1 < len(argv) else ""
        argv = argv[:i] + argv[i + 2:]
    src = argv[0] if argv else "-"
    try:
        data = json.load(sys.stdin) if src == "-" else json.load(open(src, encoding="utf-8"))
        print(json.dumps(score(data, lang), ensure_ascii=False))
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
