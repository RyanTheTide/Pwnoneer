#!/usr/bin/env python3
"""Synthetic controls for recover_md_public_modulus.py."""

import tempfile
import unittest
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from recover_md_public_modulus import recover


class ModulusRecoveryTests(unittest.TestCase):
    def test_three_distinct_headers_and_wrong_digest(self) -> None:
        private = rsa.generate_private_key(public_exponent=3, key_size=1024)
        with tempfile.TemporaryDirectory() as directory:
            paths = []
            for index in range(3):
                header = bytearray(256)
                header[:4] = b"20MD"
                header[20:28] = f"MODEL{index:03d}".encode()
                signature = private.sign(bytes(header), padding.PKCS1v15(), hashes.SHA256())
                path = Path(directory) / f"model-{index}.avh"
                path.write_bytes(header + signature + bytes(16))
                paths.append(path)

            positive = recover(paths, None, "sha256", 3, 128, "big")
            negative = recover(paths, None, "sha1", 3, 128, "big")
            self.assertTrue(positive["modulus_sized_candidate"])
            self.assertEqual(int(positive["candidate_modulus_hex"], 16),
                             private.public_key().public_numbers().n)
            self.assertFalse(negative["modulus_sized_candidate"])


if __name__ == "__main__":
    unittest.main()
