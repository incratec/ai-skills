#!/usr/bin/env python3
"""Unit tests for the chat-review scripts. Run: python3 -m unittest discover -s <scripts dir>"""
import json
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import level_score  # noqa: E402
import render_card  # noqa: E402
import session_cost  # noqa: E402
import session_usage  # noqa: E402


def card(**over):
    c = {"card_id": "k3m9qa",
         "findings": {"went_well": ["Measured usage instead of guessing"], "went_wrong": [],
                      "better_you": ["Name the target folder: \"save it in X\""], "better_ai": []},
         "skills": [{"id": "S1", "kind": "patch", "title": "report: check format first",
                     "evidence": "script stopped on an old record"},
                    {"id": "S2", "kind": "new", "title": "invoice intake", "evidence": "same steps done twice"}],
         "footer": "Cost USD 1.20 · 12 tool calls · 0 corrections"}
    c.update(over)
    return c


class RenderCard(unittest.TestCase):
    def test_valid_card_renders_once_with_prefix(self):
        out = render_card.render(card())
        self.assertIn("[chat-review v1 | card=", out)
        self.assertEqual(out.count("<script>"), 1)
        self.assertIn("prefers-color-scheme: dark", out)

    def test_html_in_findings_is_escaped(self):
        out = render_card.render(card(findings={"went_wrong": ["<img src=x onerror=alert(1)>"]}))
        self.assertNotIn("<img src=x", out)
        self.assertIn("&lt;img", out)

    def test_script_cannot_be_closed_by_data(self):
        out = render_card.render(card(footer="</script><b>x</b>"))
        script = out[out.index("<script>"):]
        self.assertEqual(script.count("</script>"), 1)

    def test_js_strings_cannot_close_script(self):
        self.assertNotIn("</", render_card._js_str("</script>"))

    def test_invalid_inputs_are_reported(self):
        self.assertTrue(render_card.check(card(card_id="BAD ID")))
        self.assertTrue(render_card.check(card(lang="fr")))
        self.assertTrue(render_card.check(card(accent="red")))
        self.assertTrue(render_card.check(card(findings={"went_well": ["x" * 161]})))
        dup = [{"id": "S1", "kind": "new", "title": "a", "evidence": "b"}] * 2
        self.assertTrue(any("duplicate" in f for f in render_card.check(card(skills=dup))))
        self.assertTrue(render_card.check(card(skills=[{"id": "S5", "kind": "new", "title": "a", "evidence": "b"}])))
        with self.assertRaises(ValueError):
            render_card.render(card(card_id=""))

    def test_german_labels(self):
        out = render_card.render(card(lang="de"))
        self.assertIn("Skill-Vorschläge", out)
        self.assertIn("Mehrwert", out)

    def test_level_line(self):
        lv = level_score.score({"errors": 0, "potential": 1})
        out = render_card.render(card(level=lv))
        self.assertIn(lv["name"], out)
        self.assertTrue(render_card.check(card(level={"emoji": "x", "name": "n", "level": 9, "points": 1, "max": 20})))

    def test_no_select_all_for_one_proposal(self):
        out = render_card.render(card(skills=card()["skills"][:1]))
        self.assertNotIn("-all\"", out)


class LevelScore(unittest.TestCase):
    def test_full_points(self):
        r = level_score.score({"errors": 0, "potential": 0, "skills": {"used": 3, "own_proposal": True}})
        self.assertEqual((r["points"], r["level"]), (20, 5))
        self.assertNotIn("strength", r)

    def test_missing_criteria_are_skipped(self):
        r = level_score.score({"errors": 4})
        self.assertEqual(r["points"], 0)
        self.assertEqual([c["name"] for c in r["criteria"]], ["errors"])

    def test_strength_and_tip(self):
        r = level_score.score({"errors": 0, "actions": {"results": 0, "messages": 4}})
        self.assertEqual(r["strength"], level_score.TEXT["en"]["strengths"]["errors"])
        self.assertEqual(r["tip"], level_score.TEXT["en"]["tips"]["actions"])

    def test_tips_fit_the_card(self):
        for lang in level_score.TEXT:
            for tip in level_score.TEXT[lang]["tips"].values():
                self.assertLessEqual(len(tip), 70, tip)

    def test_rejects_bad_input(self):
        for bad in ({}, {"errors": -1}, {"errors": True}, {"errors": 0, "levels": [["a", "b"]]}):
            with self.assertRaises(ValueError):
                level_score.score(bad)
        with self.assertRaises(ValueError):
            level_score.score({"errors": 0}, lang="fr")


def transcript_lines():
    a1 = {"role": "assistant", "id": "msg_1", "model": "model-a",
          "usage": {"input_tokens": 10, "cache_creation_input_tokens": 100,
                    "cache_read_input_tokens": 1000, "output_tokens": 5}}
    return [
        {"type": "user", "timestamp": "2026-01-01T10:00:00Z", "message": {"role": "user", "content": "hi"}},
        # one assistant message written as two lines (text block, then tool block): usage counts once
        {"type": "assistant", "timestamp": "2026-01-01T10:00:05Z",
         "message": dict(a1, content=[{"type": "text", "text": "x"}])},
        {"type": "assistant", "timestamp": "2026-01-01T10:00:06Z",
         "message": dict(a1, content=[{"type": "tool_use", "id": "t1", "name": "Bash"}])},
        {"type": "assistant", "timestamp": "2026-01-01T10:01:00Z",
         "message": {"role": "assistant", "id": "msg_2", "model": "<synthetic>",
                     "usage": {"input_tokens": 1, "output_tokens": 1},
                     "content": [{"type": "tool_use", "id": "t2", "name": "Read"}]}},
    ]


class SessionUsage(unittest.TestCase):
    def test_counts_each_message_once(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "abc.jsonl")
            with open(p, "w", encoding="utf-8") as fh:
                for line in transcript_lines():
                    fh.write(json.dumps(line) + "\n")
                fh.write("not json\n")
            r = session_usage.measure([p])
        self.assertEqual(r["requests"], 1)
        self.assertEqual(r["tokens"], {"input": 10, "cacheWrite": 100, "cacheRead": 1000, "output": 5})
        self.assertEqual({g["group"]: g["calls"] for g in r["groups"]}, {"Bash": 1})
        self.assertEqual(r["models"], ["model-a"])
        self.assertEqual((r["start"], r["end"]), ("2026-01-01T10:00:00Z", "2026-01-01T10:01:00Z"))

    def test_find_by_session_id(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "proj"))
            p = os.path.join(d, "proj", "sid-1.jsonl")
            open(p, "w").close()
            self.assertEqual(session_usage.find("sid-1", d), p)
            self.assertIsNone(session_usage.find("sid-2", d))


PRICES = {"currency": "USD", "models": {
    "model-a": {"input": 3, "cache_write": 4, "cache_read": 0.3, "output": 15},
    "model-b": {"input": 5, "cache_write": 6, "cache_read": 0.5, "output": 25}}}
USAGE = {"tokens": {"input": 1_000_000, "cacheWrite": 0, "cacheRead": 2_000_000, "output": 100_000},
         "groups": [{"group": "Bash", "calls": 3}]}


class SessionCost(unittest.TestCase):
    def test_measured_single_model(self):
        r = session_cost.compute(USAGE, PRICES, ["model-a-20260101"])
        self.assertEqual(r["cost"]["amount"], 5.1)  # 3 + 0.6 + 1.5
        self.assertEqual(r["cost"]["estimate"], "measured")
        self.assertEqual(r["footer"], "Cost USD 5.10 · 3 tool calls")

    def test_several_models_give_upper_bound(self):
        r = session_cost.compute(USAGE, PRICES, ["model-a", "model-b"])
        self.assertEqual(r["cost"]["amount"], 8.5)  # 5 + 1 + 2.5
        self.assertEqual(r["cost"]["estimate"], "upper_bound")
        self.assertTrue(r["footer"].startswith("Cost up to USD 8.50"))

    def test_currency_conversion(self):
        prices = dict(PRICES, fx={"currency": "CHF", "rate": 0.5, "date": "2026-01-01"})
        r = session_cost.compute(USAGE, prices, ["model-a"])
        self.assertEqual((r["cost"]["amount"], r["cost"]["currency"]), (2.55, "CHF"))

    def test_without_prices_shows_tokens_only(self):
        r = session_cost.compute(USAGE)
        self.assertIsNone(r["cost"])
        self.assertEqual(r["footer"], "3.1M tokens · 3 tool calls")
        self.assertEqual(r["driver"], "cacheRead")

    def test_errors(self):
        with self.assertRaises(session_cost.InputError):
            session_cost.compute(USAGE, PRICES, ["unknown"])
        with self.assertRaises(session_cost.InputError):
            session_cost.compute(USAGE, PRICES, [])
        with self.assertRaises(session_cost.InputError):
            session_cost.compute({"tokens": {"input": -1}}, PRICES, ["model-a"])


class NoPrivateData(unittest.TestCase):
    """Guard for a public repository: no e-mail addresses or absolute user paths in the skill."""

    def test_skill_files_are_clean(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        bad = re.compile(r"[\w.+-]+@(?!example\.com)[\w-]+\.[\w.]+|/Users/\w+|C:\\Users\\")
        for dirpath, _, files in os.walk(root):
            for name in files:
                if name.endswith((".md", ".py", ".json")) and name != "test_scripts.py":
                    with open(os.path.join(dirpath, name), encoding="utf-8") as fh:
                        hit = bad.search(fh.read())
                    self.assertIsNone(hit, f"{name}: {hit.group(0) if hit else ''}")


if __name__ == "__main__":
    unittest.main()
