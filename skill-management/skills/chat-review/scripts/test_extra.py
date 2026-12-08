import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import level_score  # noqa: E402
import session_cost  # noqa: E402
import session_usage  # noqa: E402


class Extra(unittest.TestCase):
    def test_cost_without_median_is_skipped(self):
        out = level_score.score({"cost": {"amount": 3.1, "median": None}, "errors": 1})
        self.assertNotIn("cost", [c[0] if isinstance(c, (list, tuple)) else c for c in out["criteria"]])

    def test_non_object_criteria_are_input_errors(self):
        for key in ("cost", "actions", "skills"):
            with self.assertRaises(level_score.InputError):
                level_score.score({key: []})

    def test_invalid_levels_override_is_rejected(self):
        for bad in ([], "", 0, False):
            with self.assertRaises(level_score.InputError):
                level_score.score({"errors": 0, "levels": bad})

    def test_malformed_price_entry_is_input_error(self):
        usage = {"tokens": {"input": 1, "cacheWrite": 0, "cacheRead": 0, "output": 1}, "groups": []}
        with self.assertRaises(session_cost.InputError):
            session_cost.compute(usage, {"models": {"model-a": []}}, ["model-a"])

    def test_find_rejects_path_segments(self):
        self.assertIsNone(session_usage.find("../../x", "~/.claude/projects"))


if __name__ == "__main__":
    unittest.main()
