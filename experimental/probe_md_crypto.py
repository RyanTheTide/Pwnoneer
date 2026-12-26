#!/usr/bin/env python3
"""Read-only probe for the reported Pioneer MD RSA/AES update layout.

Requires a public key independently obtained from the matching updater.
No key is bundled here, and a failed check does not identify the format.
Accepts a direct 20MD/23MD file or an extracted 24MD PROGRAM.DAT.
"""

import argparse
import hashlib
import json
import zlib
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


def public_operation(block: bytes, key) -> bytes:
    numbers = key.public_numbers()
    width = (numbers.n.bit_length() + 7) // 8
    if len(block) != width:
        raise ValueError("RSA block length does not match public-key modulus")
    value = pow(int.from_bytes(block, "big"), numbers.e, numbers.n)
    return value.to_bytes(width, "big")


def unpad_signed_blob(encoded: bytes) -> bytes | None:
    if not encoded.startswith(b"\x00\x01"):
        return None
    separator = encoded.find(b"\x00", 2)
    if separator < 10 or any(byte != 0xFF for byte in encoded[2:separator]):
        return None
    return encoded[separator + 1:]


def inspect(update: Path, public_key: Path) -> dict:
    with update.open("rb") as stream:
        prefix = stream.read(768)
        first_ciphertext = stream.read(65536)
    if len(prefix) != 768 or prefix[:2] not in (b"20", b"23", b"24") or prefix[2:4] != b"MD":
        raise ValueError("input does not begin with a complete MD header")
    if update.stat().st_size <= 768 or (update.stat().st_size - 768) % 16:
        raise ValueError("candidate AES-CBC area is not block aligned")

    key = serialization.load_pem_public_key(public_key.read_bytes())
    if not hasattr(key, "public_numbers"):
        raise ValueError("candidate is not an RSA public key")
    with update.open("rb") as stream:
        update_sha256 = hashlib.file_digest(stream, "sha256").hexdigest()
    result = {
        "magic": prefix[:4].decode("ascii"),
        "model": prefix[20:52].split(b"\0")[0].decode("ascii", "replace"),
        "update_sha256": update_sha256,
        "public_key_sha256": hashlib.sha256(public_key.read_bytes()).hexdigest(),
        "header_signature_verified": False,
        "wrapped_key_block_decoded": False,
        "gzip_prefix_verified": False,
    }

    # First block: test the conventional SHA-256 / PKCS#1 v1.5 signature
    # over the exact 0x100-byte plaintext header. Other schemes may exist.
    try:
        key.verify(prefix[256:512], prefix[:256], padding.PKCS1v15(), hashes.SHA256())
    except (InvalidSignature, ValueError):
        return result
    result["header_signature_verified"] = True

    # ZDI describes a second RSA block carrying an AES-256 key. Test the
    # analogous PKCS#1 type-1 encoding, taking the final 32 bytes as key.
    decoded = unpad_signed_blob(public_operation(prefix[512:768], key))
    if decoded is None or len(decoded) != 32:
        return result
    result["wrapped_key_block_decoded"] = True

    aligned = first_ciphertext[:len(first_ciphertext) // 16 * 16]
    decryptor = Cipher(algorithms.AES(decoded), modes.CBC(bytes(16))).decryptor()
    plaintext = decryptor.update(aligned) + decryptor.finalize()
    if not plaintext.startswith(b"\x1f\x8b\x08"):
        return result
    try:
        decoded_prefix = zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(plaintext)
    except zlib.error:
        return result
    result["gzip_prefix_verified"] = bool(decoded_prefix)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("update", type=Path)
    parser.add_argument("public_key_pem", type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(args.update, args.public_key_pem), indent=2))


if __name__ == "__main__":
    main()
