"""Independent cases for the H17 counting rules, without running a Swift build."""
import unittest

from indicator import describe, expected, grid, profile, verify_change


class IndicatorTest(unittest.TestCase):
    def setUp(self):
        self.base = dict(mode="open", manual=False, running=False, highlight=False, glucose=720, pump=20, last=None)

    def test_strict_boundary_and_manual_precedence(self):
        self.assertEqual(expected(self.base), (False, "loopGreen"))
        for changes in ({"glucose": 721}, {"glucose": None}, {"highlight": True}):
            self.assertEqual(expected(dict(self.base, **changes)), (True, "loopRed"))
            self.assertEqual(expected(dict(self.base, manual=True, **changes)), (True, "loopManualTemp"))
        self.assertEqual(expected(dict(self.base, pump=None)), (False, "loopGreen"))

    def test_ambiguity_counts_cases_not_unique_texts(self):
        inputs = [self.base, self.base, dict(self.base, highlight=True), dict(self.base, glucose=None),
                  dict(self.base, mode="closed"), dict(self.base, manual=True)]
        values = [dict(color=expected(c)[1], label=text)
                  for c, text in zip(inputs, ("A", "A", "A", "B", "B", "B"), strict=True)]
        self.assertEqual(profile(inputs, values, lambda c, r: r["label"]),
                         dict(cases=4, groups=2, mixedGroups=1, ambiguous=3, determined=1))
        self.assertEqual(profile(inputs, values, lambda c, r: (r["label"], c["highlight"]))["ambiguous"], 0)

    def test_color_drift_and_missing_output_are_rejected(self):
        inputs = grid()
        rows = [dict(issue=expected(c)[0], color=expected(c)[1], label="same") for c in inputs]
        report = describe(inputs, rows)
        self.assertEqual(report["indistinguishable"], 6)
        self.assertEqual(report["label"]["ambiguous"], 1280)
        self.assertEqual(report["oneBit"]["ambiguous"], 0)
        with self.assertRaises(ValueError):
            describe(inputs, rows[1:])
        rows[-1]["color"] = "secondary"
        with self.assertRaises(ValueError):
            describe(inputs, rows)

    def test_notice_cannot_erase_age_or_change_other_modes(self):
        red = dict(self.base, highlight=True)
        old = dict(issue=True, color="loopRed", label="Open Loop, not dosing, in progress")
        new = dict(old, label="Open Loop, not dosing, pump or glucose data notice, in progress")
        strings = {"not dosing": "not dosing"}
        self.assertEqual(verify_change([red], [old], [new], strings, "en_US"), 1)
        for case, faulty in [(red, old), (red, dict(new, label=new["label"].split(", in progress")[0])),
                             (dict(red, manual=True), new), (dict(red, mode="closed"), new)]:
            with self.assertRaises(ValueError):
                verify_change([case], [old], [faulty], strings, "en_US")


if __name__ == "__main__":
    unittest.main()
