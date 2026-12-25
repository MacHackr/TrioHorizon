"""Characterization of the pinned implementation, including its surprising paths."""
from pathlib import Path
import tempfile
import unittest

from extract import run_cases
from frosty import BUILD
from matrix import SHAPES, challenges, event, fixture_cases, oracle, primary, score, truth, view


class FrostyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        BUILD.mkdir(parents=True, exist_ok=True)
        cls.primary = primary()
        cases = cls.primary + list(challenges()) + list(fixture_cases())
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            results = run_cases(Path(tmp), cases)
        cls.results = results[:len(cls.primary)]
        cls.rows = {case["name"]: row for case, row in zip(cases, results, strict=True)}
        if len(cls.rows) != len(results):
            raise ValueError("case ids must be unique")

    def get(self, *args, **kwargs):
        return self.rows[event(*args, **kwargs)["name"]]

    def test_orders_and_stop_on_error(self):
        for case, row in zip(self.primary, self.results, strict=True):
            with self.subTest(case=case["name"]):
                allowed = case["mode"] == "closed" and case["condition"] not in ("manual", "suspended")
                order = list(SHAPES[case["plan"]]) if allowed else []
                if case["condition"].startswith("basal-"):
                    order = ["basal"]
                self.assertEqual(order, [c["kind"] for c in row["calls"]])
                for cmd in row["calls"]:
                    self.assertTrue(cmd["automatic"])
                    self.assertEqual(cmd["argument"], 1 if cmd["kind"] == "basal" else 0.1)
                    self.assertEqual(cmd.get("duration"), 1800 if cmd["kind"] == "basal" else None)
                self.assertEqual(row["effects"].count("released"), 1)
                self.assertEqual(row["effects"].count("stats"), 1)
                self.assertEqual("processError" in row["effects"], "error" in row)
                self.assertEqual("upload" in row["effects"], "error" not in row)

    def test_same_visible_information_different_command_results(self):
        for problem in ("uncertain", "error"):
            for prior in (True, False):
                a, b = [event("both", kind + "-" + problem, prior) for kind in ("basal", "bolus")]
                r, s = self.rows[a["name"]], self.rows[b["name"]]
                self.assertNotEqual(truth(r), truth(s))
                for extended in (False, True):
                    self.assertEqual(view(a, r, extended), view(b, s, extended))
                self.assertFalse(r["basalLog"])
                self.assertTrue(s["basalLog"])
                self.assertEqual(r["markers"], ["basalFailed"])
                self.assertEqual(s["markers"], ["basalReturned", "bolusFailed"])
                different = {"calls", "basalLog", "markers"}
                self.assertEqual({k: v for k, v in r.items() if k not in different},
                                 {k: v for k, v in s.items() if k not in different})

    def test_log_calls_at_the_driver_boundary(self):
        for name, row in self.rows.items():
            with self.subTest(case=name):
                expected = [call["kind"] + ("Returned" if call["result"] == "returned" else "Failed")
                            for call in row["calls"]]
                self.assertEqual(row["markers"], expected)
                self.assertEqual(row["basalLog"], "basalReturned" in expected)
        self.assertEqual(self.get("both")["markers"], ["basalReturned", "bolusReturned"])
        self.assertEqual(self.get("both", "suspended")["markers"], [])

    def test_success_without_new_call(self):
        normal = self.get("idle")
        suspended = self.get("both", "suspended", True)
        for row in (normal, suspended):
            self.assertEqual(row["loopStatus"], "Success")
            self.assertEqual(row["calls"], [])
            self.assertEqual(row["ring"], "loopGreen")
        self.assertTrue(normal["rows"][-1]["enacted"])
        self.assertFalse(suspended["rows"][-1]["enacted"])
        self.assertEqual(suspended["shown"]["key"], "old")
        self.assertEqual(suspended["loopAge"], 60)

    def test_guardrails_and_input_edges(self):
        for cause in ("invalid-cgm", "pump-gone", "calculation-fails", "fetch-fails", "read-fails", "no-row"):
            for prior in (True, False):
                row = self.get("both", cause, prior)
                self.assertIn("error", row)
                self.assertFalse(row["calls"])
        self.assertFalse(self.rows["stale-bg-error"]["calls"])
        self.assertEqual(self.get("zero")["calls"][0]["argument"], 0)
        self.assertFalse(self.get("no-duration")["calls"])
        self.assertFalse(self.get("negative")["calls"])
        self.assertEqual(self.get("idle", "device-issue", mode="open")["ring"], "loopRed")
        for age, expected in ((-1, "loopGreen"), (330, "loopGreen"), (331, "loopYellow"),
                              (630, "loopYellow"), (631, "loopRed")):
            self.assertEqual(self.get("basal", elapsed=age)["ring"], expected)

    def test_two_independent_lookups(self):
        self.assertEqual(self.get("both", "save-fails", True)["selected"], "old")
        self.assertEqual(self.get("both", "foreign-row")["selected"], "other")
        late = self.get("both", "late-row")
        self.assertEqual(late["selected"], "new")
        self.assertEqual(late["reported"], "other")
        self.assertEqual(self.get("both", "calculation-fails", True)["reported"], "old")

    def test_information_oracles(self):
        scores = [score(self.results, oracle(self.primary, self.results, extra)) for extra in (False, True)]
        self.assertLessEqual(scores[0]["correct"], scores[1]["correct"])
        for result in scores:
            self.assertEqual(result["wrong"], 0)
            self.assertEqual(result["questions"], 96)
            self.assertGreater(result["unknown"], 0)
            self.assertGreater(result["complete"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
