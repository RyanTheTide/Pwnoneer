#!/usr/bin/env python3
"""Synthetic positive and wrong-key controls for probe_md_crypto.py."""

import gzip
import os
import tempfile
import unittest
from pathlib import Path

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from probe_md_crypto import inspect


class MdCryptoProbeTests(unittest.TestCase):
    def test_synthetic_layout_and_wrong_key(self) -> None:
        private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        public = private.public_key()
        header = bytearray(256)
        header[:4] = b"20MD"
        header[20:29] = b"TESTMODEL"
        signature = private.sign(bytes(header), padding.PKCS1v15(), hashes.SHA256())

        aes_key = os.urandom(32)
        numbers = private.private_numbers()
        encoded = b"\x00\x01" + b"\xff" * (256 - 3 - 32) + b"\x00" + aes_key
        wrapped = pow(int.from_bytes(encoded, "big"), numbers.d,
                      numbers.public_numbers.n).to_bytes(256, "big")
        plaintext = gzip.compress(b"synthetic firmware proof" * 100)
        plaintext += bytes(-len(plaintext) % 16)
        encryptor = Cipher(algorithms.AES(aes_key), modes.CBC(bytes(16))).encryptor()
        ciphertext = encryptor.update(plaintext) + encryptor.finalize()

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            update, good, wrong = (root / name for name in ("test.md", "good.pem", "wrong.pem"))
            update.write_bytes(header + signature + wrapped + ciphertext)
            good.write_bytes(public.public_bytes(serialization.Encoding.PEM,
                                                  serialization.PublicFormat.SubjectPublicKeyInfo))
            other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            wrong.write_bytes(other.public_key().public_bytes(
                serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))

            positive = inspect(update, good)
            negative = inspect(update, wrong)
            self.assertTrue(positive["header_signature_verified"])
            self.assertTrue(positive["wrapped_key_block_decoded"])
            self.assertTrue(positive["gzip_prefix_verified"])
            self.assertFalse(negative["header_signature_verified"])
            self.assertFalse(negative["gzip_prefix_verified"])


if __name__ == "__main__":
    unittest.main()
