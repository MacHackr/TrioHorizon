"""Negative controls for release-source reconstruction."""
import unittest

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


if __name__ == "__main__":
    unittest.main(verbosity=2)
