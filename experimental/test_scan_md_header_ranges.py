#!/usr/bin/env python3
"""Synthetic positive and independent-key controls for the MD range scan."""

import tempfile
import unittest
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from scan_md_header_ranges import scan


def prefix(key, marker: int) -> bytes:
    header = bytearray(256)
    header[:4] = b"24MD"
    header[20] = marker
    signed = key.sign(bytes(header), padding.PKCS1v15(), hashes.SHA256())
    return bytes(header) + signed


class ScanTests(unittest.TestCase):
    def test_shared_rsa_key_is_found_and_independent_key_is_rejected(self) -> None:
        shared = rsa.generate_private_key(public_exponent=3, key_size=2048)
        separate = rsa.generate_private_key(public_exponent=3, key_size=2048)
        with tempfile.TemporaryDirectory() as folder:
            left, right = Path(folder) / "left.bin", Path(folder) / "right.bin"
            left.write_bytes(prefix(shared, 0x41))
            right.write_bytes(prefix(shared, 0x42))
            positive = scan([left, right])
            self.assertTrue(any(row["modulus_sized_candidate"] and
                                row["header_end_hex"] == "0x100" and
                                row["hash"] == "sha256" and
                                row["encoding"] == "pkcs1_der" and
                                row["signature_byteorder"] == "big"
                                for row in positive["cases"]))
            right.write_bytes(prefix(separate, 0x42))
            negative = scan([left, right])
            self.assertEqual(negative["modulus_sized_candidates"], 0)


if __name__ == "__main__":
    unittest.main()
