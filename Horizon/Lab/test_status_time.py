"""H18. Negative controls and boundary values independent of the extracted Swift program."""
import unittest

from status_time import compress, expected_title, snapshot, validate


class StatusTimes(unittest.TestCase):
    def setUp(self):
        self.case = dict(mode="closed", condition="bolus-uncertain", elapsed=60)
        self.row = dict(key="old", ageAtEnd=240, enacted=True, reported=True)
        self.result = dict(loopAge=300, shown=self.row)
        self.keys = {"Enacted at %@": "at %@", "Trio has not looped in %lld minutes.": "%lld min",
                     "Not looping.": "none", "looping normally": "normal"}

    def test_title_plateau_and_rounding_tie(self):
        for t, title in ((60, "at 08:56"), (61, "5 min"), (89, "5 min"), (90, "6 min")):
            state = snapshot(self.case, self.result, t)
            self.assertEqual(expected_title(state, "de_DE", self.keys), title)

    def test_prior_row_and_current_success_can_have_different_times(self):
        paused = dict(self.case, condition="suspended")
        state = snapshot(paused, dict(self.result, loopAge=60), 91)
        self.assertEqual((state["last"], state["selectedAge"]), (91, 331))
        valid = dict(color="loopGreen", issue=False, label="normal", sheet=dict(title="6 min", badge="loopGreen"))
        self.assertTrue(validate(state, valid, "de_DE", self.keys))
        for faulty in [dict(valid, label="old"), dict(valid, sheet=dict(title="at 08:56", badge="loopGreen")),
                       dict(valid, sheet=dict(title="6 min", badge="loopYellow"))]:
            with self.assertRaises(ValueError):
                validate(state, faulty, "de_DE", self.keys)

    def test_no_previous_row(self):
        state = snapshot(self.case, {}, 60)
        self.assertEqual((state["last"], state["selectedAge"]), (None, None))
        self.assertEqual(expected_title(state, "de_DE", self.keys), "none")
        with self.assertRaises(ValueError):
            snapshot(self.case, dict(self.result, shown=dict(self.row, enacted=False)), 60)

    def test_repeated_values_do_not_merge_across_intervening_change(self):
        groups = compress(["a", "a", "b", "a", "c", "c"])
        self.assertEqual([(r["start"], r["end"]) for r in groups], [(0, 1), (2, 2), (3, 3), (4, 5)])


if __name__ == "__main__":
    unittest.main()
