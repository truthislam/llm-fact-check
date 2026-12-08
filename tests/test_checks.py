import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from examples.demo import drop_minus_signs, make_table, run, table_spec  # noqa: E402
from llm_fact_check import (  # noqa: E402
    check, hedge_ratio, numbers, overclaims, reconcile, unsupported_numbers,
)

ROWS = [
    {"high": 2.0, "low": 0.5, "diff": 1.5},
    {"high": -1.2, "low": 0.5, "diff": -1.7},
    {"high": 0.3, "low": -0.4, "diff": 0.7},
]


class TableIntegrity(unittest.TestCase):
    def test_a_correct_table_adds_up(self):
        r = reconcile(ROWS, "high", "low", "diff")
        self.assertTrue(r["ok"])
        self.assertEqual((r["reconciled"], r["total"]), (3, 3))

    def test_a_dropped_minus_sign_is_caught_and_named(self):
        broken = [dict(ROWS[0]), {"high": 1.2, "low": 0.5, "diff": 1.7}, dict(ROWS[2])]
        r = reconcile(broken, "high", "low", "diff")
        self.assertFalse(r["ok"])
        self.assertEqual(r["failures"][0]["row"], 1)
        # Several sign flips can explain one row (here: low was -0.5, or high and
        # diff were negative). The check names the smallest one; it cannot know
        # which cell really lost its sign, only that one probably did.
        flip = r["failures"][0]["sign_flip"]
        self.assertEqual(len(flip), 1)
        fixed = {k: (-v if k in flip else v) for k, v in broken[1].items()}
        self.assertTrue(reconcile([fixed], "high", "low", "diff")["ok"])

    def test_a_wrong_number_that_no_sign_flip_explains_is_still_caught(self):
        r = reconcile([{"high": 2.0, "low": 0.5, "diff": 9.9}], "high", "low", "diff")
        self.assertFalse(r["ok"])
        self.assertIsNone(r["failures"][0]["sign_flip"])

    def test_rounding_within_tolerance_is_not_a_failure(self):
        self.assertTrue(reconcile([{"a": 1.26, "b": 0.5, "d": 0.8}], "a", "b", "d")["ok"])

    def test_other_operations(self):
        self.assertTrue(reconcile([{"a": 2, "b": 3, "t": 5}], "a", "b", "t", op="+")["ok"])
        with self.assertRaises(ValueError):
            reconcile(ROWS, "high", "low", "diff", op="/")


class SummaryChecks(unittest.TestCase):
    def test_numbers_are_read_with_commas_and_decimals(self):
        self.assertEqual(numbers("1,250 people, 3.5% and -2"), [1250.0, 3.5, 2.0])

    def test_an_invented_number_is_caught(self):
        self.assertEqual(unsupported_numbers("n = 40, mean 3.2", "n = 40, mean 3.8"), [3.8])

    def test_a_declared_derived_number_is_allowed(self):
        self.assertEqual(unsupported_numbers("12 and 8", "a total of 20", derived=[20]), [])

    def test_overclaiming_words(self):
        self.assertEqual(overclaims("This proves it works, conclusively."), ["conclusively", "proves"])
        self.assertEqual(overclaims("This suggests it may work."), [])

    def test_stripped_hedging_is_measured(self):
        source = "The results suggest the drug may help some patients."
        self.assertLess(hedge_ratio(source, "The drug helps patients."), 1.0)
        self.assertIsNone(hedge_ratio("The drug helps.", "The drug helps."))


class Gate(unittest.TestCase):
    def test_verdicts(self):
        src = "Scores may rise. Group A 3.2, group B 2.1."
        self.assertEqual(check(src, "Scores may rise: 3.2 and 2.1.")["verdict"], "pass")
        self.assertEqual(check(src, "Scores rise: 3.2 and 2.1.")["verdict"], "warn")
        self.assertEqual(check(src, "Scores may rise: 3.2 and 4.0.")["verdict"], "fail")
        self.assertEqual(check(src, "This may prove 3.2.")["verdict"], "fail")


class TheFailureThisRepoExistsFor(unittest.TestCase):
    """Same pipeline, clean parse vs. a parse that dropped the minus signs."""

    def test_control_number_matching_alone_misses_the_broken_parse(self):
        # A check that cannot fail proves nothing. Number matching is the usual
        # "is it grounded?" check, and here it passes a wrong summary.
        self.assertEqual(run(1)["broken"]["numbers_only_check"], "pass")

    def test_the_full_check_fails_the_broken_parse_and_passes_the_clean_one(self):
        for seed in (1, 2, 3):
            r = run(seed)
            self.assertEqual(r["clean"]["full_check"]["verdict"], "pass", seed)
            self.assertEqual(r["broken"]["full_check"]["verdict"], "fail", seed)
            checks = {p["check"] for p in r["broken"]["full_check"]["problems"]}
            self.assertIn("table_integrity", checks)

    def test_without_the_table_check_the_broken_parse_gets_through(self):
        # Proves the table check is what catches it: switch it off and the wrong
        # summary passes every other check.
        always_ok = lambda *a, **k: {"ok": True, "reconciled": 0, "total": 0, "failures": []}  # noqa: E731
        # Patch the module object: on Python 3.10 the dotted path resolves to the
        # check() function, which the package re-exports under the same name.
        with mock.patch.object(sys.modules["llm_fact_check.check"], "reconcile", always_ok):
            self.assertEqual(run(1)["broken"]["full_check"]["verdict"], "pass")

    def test_most_failing_rows_point_to_a_sign_flip(self):
        rows = drop_minus_signs(make_table(1))
        r = reconcile(rows, "high", "low", "diff")
        flips = [f for f in r["failures"] if f["sign_flip"]]
        self.assertGreater(len(flips), len(r["failures"]) / 2)

    def test_the_table_spec_matches_the_demo(self):
        spec = table_spec(make_table(1))
        self.assertEqual((spec["a"], spec["b"], spec["result"]), ("high", "low", "diff"))


if __name__ == "__main__":
    unittest.main()
