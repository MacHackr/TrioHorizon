"""Coverage controls for H14. These checks do not assume any observer response."""
import unittest

from negative_evidence import coverage, variants


class CoverageTests(unittest.TestCase):
    def one(self, basal=None, bolus=None, selected=True):
        cases = [dict(name="synthetic")]
        commands = [dict(kind=kind, result=result) for kind, result in (("basal", basal), ("bolus", bolus)) if result]
        rows = [dict(selected=selected, calls=commands)]
        labels, items = zip(*variants(cases, rows), strict=True)
        coverage(cases, rows, labels, items)
        return cases, rows, labels, items

    def test_exact_cardinality_including_the_intact_case(self):
        for args, count in [
            (dict(selected=False), 1),
            (dict(), 8),
            (dict(basal="returned"), 32),
            (dict(bolus="uncertainDelivery"), 32),
            (dict(basal="communication"), 16),
            (dict(basal="returned", bolus="communication"), 128),
            (dict(basal="returned", bolus="returned"), 128),
        ]:
            with self.subTest(**args):
                _, _, labels, _ = self.one(**args)
                self.assertEqual(sum(s not in ("swapped", "falseSkip") for s in labels), count)

    def test_second_decision_unreachable_after_first_error(self):
        _, _, labels, steps = self.one(basal="uncertainDelivery")
        self.assertNotIn("noSkip", labels)
        self.assertFalse(any(s.startswith("bolus.") for item in steps for s in item["omit"]))
        self.assertIn("noSkip", self.one(bolus="uncertainDelivery")[2])

    def test_missing_duplicate_and_phantom_defects_are_rejected(self):
        cases, rows, labels, steps = self.one()
        with self.assertRaises(ValueError):
            coverage(cases, rows, labels[1:], steps[1:])
        with self.assertRaises(ValueError):
            coverage(cases, rows, labels, steps[1:] + (steps[1],))
        with self.assertRaises(ValueError):
            coverage(cases, rows, labels, (dict(steps[0], omit=["unreachable"]),) + steps[1:])


if __name__ == "__main__":
    unittest.main(verbosity=2)
