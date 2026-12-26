#!/usr/bin/env python3
"""Synthetic shared-key and independent-key controls for endian RSA scan."""

import tempfile
import unittest
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric import rsa

from recover_md_public_modulus import encoded_digest
from scan_md_rsa_endian import scan


def prefix(key, marker: int) -> bytes:
    header = bytearray(256)
    header[:4] = b"20MD"
    header[20] = marker
    encoded = encoded_digest(bytes(header), "sha256", 256,
                             "pkcs1_der").to_bytes(256, "big")
    message = int.from_bytes(encoded, "little")
    numbers = key.private_numbers()
    signature = pow(message, numbers.d, numbers.public_numbers.n)
    return bytes(header) + signature.to_bytes(256, "little")


class EndianScanTests(unittest.TestCase):
    def test_little_endian_shared_key_and_independent_key(self) -> None:
        shared = rsa.generate_private_key(public_exponent=3, key_size=2048)
        separate = rsa.generate_private_key(public_exponent=3, key_size=2048)
        with tempfile.TemporaryDirectory() as folder:
            left, right = Path(folder) / "left.bin", Path(folder) / "right.bin"
            left.write_bytes(prefix(shared, 0x41))
            right.write_bytes(prefix(shared, 0x42))
            positive = scan([left, right], exponent=3, algorithms=("sha256",))
            self.assertTrue(any(row["modulus_sized_candidate"] and
                                row["signature_byteorder"] == "little" and
                                row["encoded_message_byteorder"] == "little"
                                for row in positive["cases"]))
            right.write_bytes(prefix(separate, 0x42))
            negative = scan([left, right], exponent=3, algorithms=("sha256",))
            self.assertEqual(negative["modulus_sized_candidates"], 0)


if __name__ == "__main__":
    unittest.main()
