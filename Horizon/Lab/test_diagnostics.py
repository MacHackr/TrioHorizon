"""Cross-check H9 on a larger vocabulary of words than the measured runs contain."""
from itertools import product
import unittest

from diagnostics import MODELS, SUBSETS, confusable, examine, outputs, two_call_failure


class DiagnosticTests(unittest.TestCase):
    def test_distance_including_repeated_symbols(self):
        alphabet = ("A", "B")
        words = [w for n in range(5) for w in product(alphabet, repeat=n)]
        for model in MODELS:
            for x, y in product(words, repeat=2):
                direct = bool(outputs(x, alphabet, model) & outputs(y, alphabet, model))
                self.assertEqual(direct, confusable(x, y, model), (x, y, model))

    def test_exact_membership(self):
        a, b = ("A", "B")
        word = (a, b)
        self.assertEqual(outputs(word, word, "exact"), {word})
        self.assertEqual(outputs(word, word, "omit"), {word, (b,), (a,)})
        self.assertEqual(outputs(word, word, "anyLoss"), {word, (b,), (a,), ()})
        self.assertNotIn((b, a), outputs(word, word, "either"))
        self.assertIn((b, a), outputs(word, word, "oneEach"))
        self.assertNotIn((), outputs(word, word, "oneEach"))
        self.assertIn((b,), outputs((), word, "insert"))
        self.assertEqual(len(set(SUBSETS)), 16)
        with self.assertRaises(ValueError):
            outputs(word, word, "invalid")

    def test_one_missing_line_or_one_extra_line(self):
        x, y = ("A",), ("B", "C")
        for model in ("omit", "insert", "either"):
            self.assertFalse(confusable(x, y, model))
        for model in ("oneEach", "anyLoss"):
            self.assertTrue(confusable(x, y, model))

    def test_keep_one_question_without_guessing_the_other(self):
        truths = [("error", "notCalled"), ("returned", "notCalled"), ("returned", "returned")]
        scores, witness = examine([1, 1, 2], truths, [("A",), ("B",), ("A",)], ("A", "B"), "omit")
        self.assertEqual(scores, dict(unchanged=6, guaranteed=4, complete=1))
        self.assertEqual(witness, dict(first=1, second=2, received=[]))

    def test_explicit_decision_boundary(self):
        x = ("basalReturned",)
        self.assertEqual(two_call_failure("communication", x), ("returned", "error"))
        self.assertEqual(two_call_failure("communication", x, allow_replacement=True), (None, None))
        self.assertEqual(two_call_failure("uncertainDelivery", ()), ("uncertainDelivery", "notCalled"))
        self.assertEqual(two_call_failure("communication", ("basalFailed",)*4), (None, None))
        with self.assertRaises(ValueError):
            two_call_failure("other", x)

    def test_no_assumption_of_uniform_corruption(self):
        # Same guaranteed coverage with one or two symbols despite different counts of possible insertions.
        for alphabet in (("A",), ("A", "B")):
            scores, _ = examine([1, 1], [("x", "y"), ("y", "x")], [(), ("A",)], alphabet, "insert")
            self.assertEqual(scores, dict(unchanged=2, guaranteed=0, complete=0))


if __name__ == "__main__":
    unittest.main(verbosity=2)
