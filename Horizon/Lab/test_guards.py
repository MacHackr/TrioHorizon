"""Negative controls for release-source reconstruction."""
import unittest

from branch_source import END, START, check_active, instrument, release_decisions
from replay import disabled_bytes


class GuardTests(unittest.TestCase):
    def test_inactive_source_is_byte_exact(self):
        original = b"#if DEBUG\r\n\tcall()\r\n#endif\r\n"
        instrumented = (b"#if DEBUG\r\n  #if TRIO_HORIZON\nobserve()\n#else\n\tcall()\r\n"
                        b"  #endif\n#if TRIO_HORIZON\nobserveReturn()\n#endif\n#endif\r\n")
        self.assertEqual(disabled_bytes(instrumented), original)
        self.assertNotEqual(disabled_bytes(instrumented.replace(b"\r\n", b"\n")), original)
        self.assertNotEqual(disabled_bytes(instrumented.replace(b"call()", b"other()")), original)

    def test_reject_unsupported_directives_in_blocks(self):
        flag = b"#if TRIO_HORIZON\n"
        for inner in (flag, b"#if DEBUG\n", b"#elseif DEBUG\n", b"#else\n#else\n"):
            with self.subTest(inner=inner), self.assertRaises(ValueError):
                disabled_bytes(flag + inner + b"#endif\n")
        with self.assertRaises(ValueError):
            disabled_bytes(flag + b"observe()\n")

    def test_decision_witnesses_are_only_insertions(self):
        release = release_decisions()
        fragment = START + instrument(release) + END
        check_active(fragment)
        self.assertEqual(disabled_bytes(fragment), START + release + END)
        active = fragment.split(b"        #else\n")[0]
        for kind in (b"basal", b"bolus"):
            self.assertEqual(active.count(b"entered." + kind + b" = true\n"), 1)
            self.assertEqual(active.count(b"entered." + kind + b" = false\n"), 1)

    def test_active_only_drift_can_pass_disabled_check_but_must_fail_second_guard(self):
        release = release_decisions()
        fragment = START + instrument(release) + END
        for before, after in (
            (b"== .orderedDescending", b"!= .orderedDescending"),
            (b"try await performBasal", b"try await somethingElse"),
            (b"try await performBolus", b"unexpected()\n            try await performBolus"),
            (b"entered.basal = true", b"entered.bolus = true"),
            (b"entered.bolus = false", b"entered.bolus = true"),
            (b"horizon?.recordBranches(entered)", b""),
        ):
            with self.subTest(before=before):
                drift = fragment.replace(before, after, 1)
                self.assertEqual(disabled_bytes(drift), START + release + END)
                with self.assertRaises(ValueError):
                    check_active(drift)


if __name__ == "__main__":
    unittest.main(verbosity=2)
