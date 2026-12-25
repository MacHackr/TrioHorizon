"""H19. Independent arithmetic, same-minute, attribution and detail controls."""
from copy import deepcopy
import unittest

from error_time import ORIGINAL, TYPES, WRAPPER, assess, scenarios


class ErrorTime(unittest.TestCase):
    def setUp(self):
        self.cases = scenarios()
        self.strings = {key: key for key in (*TYPES.values(), ORIGINAL, WRAPPER)}
        self.release, self.revised = [], []
        for example in self.cases:
            path = example["source"]
            if path in ("empty", "clear"):
                for rows in (self.release, self.revised):
                    rows.append(dict(lines=[], emissions=2 if path == "clear" else 0))
                continue
            seconds = example["sent"] + example["delay"]
            time = f"9:{seconds // 60:02} AM"
            text = TYPES.get(example["kind"], "system text")
            if path != "loop":
                text = f"Pump Error ({text})."
            record = dict(emissions=1, stamp=seconds, description=text)
            self.release.append(dict(record, lines=[f"Loop at {time} failed.", text]))
            self.revised.append(dict(record, lines=[f"Error · added to status at {time}", text]))

    def run_checks(self, revised=None, control=None):
        return assess("en_US", self.strings, self.cases, self.release,
                      self.release if control is None else control,
                      self.revised if revised is None else revised)

    def test_equal_heading_does_not_imply_equal_details(self):
        before, after = self.run_checks()
        self.assertEqual(before["pairs"]["loop/driver"], dict(total=60, sameHeading=60, sameBoth=0))
        self.assertEqual(after["sourcesStillAmbiguous"], 60)
        self.assertEqual(after["changed"], {"loop": 60, "driver": 60, "manual": 60})

    def test_timestamp_and_visible_minute_are_separate(self):
        before, _ = self.run_checks()
        self.assertEqual(before["differentMinute"], 120)
        self.assertEqual(before["changedAtOneSecond"], 15)
        self.assertEqual([x["sameMinute"] for x in before["times"] if x["delay"] == 1], [True, False])
        self.assertEqual(self.release[1]["lines"], self.release[0]["lines"])
        self.release[1]["stamp"] = 0
        with self.assertRaisesRegex(ValueError, "time or publication"):
            self.run_checks()

    def test_changed_time_title_or_body_is_detected(self):
        for field in ("stamp", "title", "detail", "clear"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                faulty = deepcopy(self.revised)
                if field == "stamp":
                    faulty[1]["stamp"] = 0
                elif field == "title":
                    faulty[7]["lines"][0] = self.release[7]["lines"][0]
                elif field == "detail":
                    faulty[60]["lines"][1] = self.release[0]["lines"][1]
                else:
                    faulty[-1] = self.revised[0]
                self.run_checks(faulty)

    def test_disabled_branch_drift_and_missing_cases_are_detected(self):
        with self.assertRaisesRegex(ValueError, "disabled branch"):
            self.run_checks(control=self.revised)
        with self.assertRaises(ValueError):
            self.run_checks(self.revised[:-1])


if __name__ == "__main__":
    unittest.main()
