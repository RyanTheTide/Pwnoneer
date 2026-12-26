#!/usr/bin/env python3
"""Edge controls for the Gemini stock-check verifier."""

import unittest

from verify_gemini_update import qt5_text_from_digest


class QtDigestTests(unittest.TestCase):
    def test_invalid_continuation_is_reprocessed(self) -> None:
        self.assertEqual(qt5_text_from_digest(bytes.fromhex("e8906a")), "\ufffd\ufffdj")
        self.assertNotEqual(qt5_text_from_digest(bytes.fromhex("e8906a")),
                            bytes.fromhex("e8906a").decode("utf-8", "replace"))

    def test_nul_ends_const_char_input(self) -> None:
        self.assertEqual(qt5_text_from_digest(b"A\x00B"), "A")

    def test_valid_multibyte(self) -> None:
        self.assertEqual(qt5_text_from_digest("é".encode()), "é")


if __name__ == "__main__":
    unittest.main()
