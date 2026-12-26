#!/usr/bin/env python3
"""Test a conventional RSA-signature hypothesis on Pioneer MD headers.

Given at least two differently signed 0x100-byte headers, calculate
gcd(signature**exponent - PKCS1_v1_5_digest_info(header)). A correct
common RSA key and digest convention yield a modulus-sized gcd. This
does not decrypt or modify the update. libgmp is used for the large gcd.
"""

import argparse
import ctypes
import ctypes.util
import hashlib
import json
import zipfile
from pathlib import Path


DER_PREFIX = {
    "md5": bytes.fromhex("3020300c06082a864886f70d020505000410"),
    "sha1": bytes.fromhex("3021300906052b0e03021a05000414"),
    "sha256": bytes.fromhex("3031300d060960864801650304020105000420"),
}
ENCODINGS = ("pkcs1_der", "pkcs1_raw", "pkcs1_raw_reversed",
             "raw_tail", "raw_head", "zero_raw")


def signed_header(path: Path, member: str | None, rsa_bytes: int) -> tuple[bytes, bytes]:
    size = 256 + rsa_bytes
    if member:
        with zipfile.ZipFile(path) as archive:
            with archive.open(member) as stream:
                prefix = stream.read(size)
    else:
        with path.open("rb") as stream:
            prefix = stream.read(size)
    if len(prefix) != size or prefix[:2] not in (b"20", b"23", b"24") or prefix[2:4] != b"MD":
        raise ValueError(f"invalid or short MD header in {path}")
    return prefix[:256], prefix[256:]


def encoded_digest(header: bytes, algorithm: str, rsa_bytes: int,
                   encoding: str = "pkcs1_der") -> int:
    digest = hashlib.new(algorithm, header).digest()
    if encoding == "raw_tail":
        result = digest.rjust(rsa_bytes, b"\0")
    elif encoding == "raw_head":
        result = digest.ljust(rsa_bytes, b"\0")
    elif encoding == "zero_raw":
        result = b"\0\x01" + b"\0" * (rsa_bytes - len(digest) - 2) + digest
    elif encoding in ("pkcs1_der", "pkcs1_raw", "pkcs1_raw_reversed"):
        info = DER_PREFIX[algorithm] + digest if encoding == "pkcs1_der" else (
            digest[::-1] if encoding == "pkcs1_raw_reversed" else digest)
        count = rsa_bytes - len(info) - 3
        if count < 8:
            raise ValueError("RSA width is too short for PKCS#1 v1.5 encoding")
        result = b"\x00\x01" + b"\xff" * count + b"\x00" + info
    else:
        raise ValueError(f"unsupported digest encoding: {encoding}")
    if len(result) != rsa_bytes:
        raise ValueError("RSA width is too short for selected digest encoding")
    return int.from_bytes(result, "big")


class Gmp:
    class Integer(ctypes.Structure):
        _fields_ = [("alloc", ctypes.c_int), ("size", ctypes.c_int),
                    ("limbs", ctypes.POINTER(ctypes.c_ulong))]

    def __init__(self) -> None:
        library_name = ctypes.util.find_library("gmp")
        if not library_name:
            raise RuntimeError("libgmp is required for modulus recovery")
        library = ctypes.CDLL(library_name)
        pointer = ctypes.POINTER(self.Integer)
        definitions = {
            "init": ([pointer], None),
            "clear": ([pointer], None),
            "set_str": ([pointer, ctypes.c_char_p, ctypes.c_int], ctypes.c_int),
            "pow_ui": ([pointer, pointer, ctypes.c_ulong], None),
            "sub": ([pointer, pointer, pointer], None),
            "gcd": ([pointer, pointer, pointer], None),
            "sizeinbase": ([pointer, ctypes.c_int], ctypes.c_size_t),
            "get_str": ([ctypes.c_char_p, ctypes.c_int, pointer], ctypes.c_char_p),
        }
        self.functions = {}
        for name, (arguments, result) in definitions.items():
            function = getattr(library, "__gmpz_" + name)
            function.argtypes = arguments
            function.restype = result
            self.functions[name] = function

    def new(self, value: int = 0) -> "GmpValue":
        return GmpValue(self, value)


class GmpValue:
    def __init__(self, library: Gmp, value: int) -> None:
        self.library = library
        self.value = Gmp.Integer()
        library.functions["init"](self.pointer())
        if library.functions["set_str"](self.pointer(), format(value, "x").encode(), 16):
            raise ValueError("could not initialize GMP integer")

    def pointer(self):
        return ctypes.byref(self.value)

    def as_int(self) -> int:
        functions = self.library.functions
        buffer = ctypes.create_string_buffer(functions["sizeinbase"](self.pointer(), 16) + 3)
        functions["get_str"](buffer, 16, self.pointer())
        return int(buffer.value, 16)

    def close(self) -> None:
        if self.value is not None:
            self.library.functions["clear"](self.pointer())
            self.value = None


def recover(paths: list[Path], member: str | None, algorithm: str,
            exponent: int, rsa_bytes: int, byteorder: str,
            encoding: str = "pkcs1_der") -> dict:
    if len(paths) < 2:
        raise ValueError("at least two model-specific updates are required")
    library = Gmp()
    values = []
    samples = []
    try:
        for path in paths:
            header, signature = signed_header(path, member, rsa_bytes)
            signed = int.from_bytes(signature, byteorder)
            encoded = encoded_digest(header, algorithm, rsa_bytes, encoding)
            base = library.new(signed)
            difference = library.new()
            expected = library.new(encoded)
            library.functions["pow_ui"](difference.pointer(), base.pointer(), exponent)
            library.functions["sub"](difference.pointer(), difference.pointer(), expected.pointer())
            base.close()
            expected.close()
            values.append(difference)
            samples.append({"file": str(path), "header_sha256": hashlib.sha256(header).hexdigest(),
                            "signature_sha256": hashlib.sha256(signature).hexdigest()})

        common = library.new()
        library.functions["gcd"](common.pointer(), values[0].pointer(), values[1].pointer())
        for difference in values[2:]:
            library.functions["gcd"](common.pointer(), common.pointer(), difference.pointer())
        modulus = common.as_int()
        common.close()
        raw_bits = modulus.bit_length()
        # With only a few samples the gcd can include a small accidental
        # cofactor. RSA moduli have no small prime factor; remove those while
        # preserving a modulus-width candidate.
        for factor in range(2, 1001):
            while (modulus.bit_length() > rsa_bytes * 8 and
                   modulus % factor == 0 and
                   (modulus // factor).bit_length() >= rsa_bytes * 8 - 8):
                modulus //= factor
        result = {"hash": algorithm, "encoding": encoding, "exponent": exponent,
                  "signature_byteorder": byteorder,
                  "raw_gcd_bits": raw_bits, "candidate_modulus_bits": modulus.bit_length(),
                  "samples": samples,
                  "modulus_sized_candidate": rsa_bytes * 8 - 8 <= modulus.bit_length() <= rsa_bytes * 8}
        if result["modulus_sized_candidate"]:
            result["signature_relations_hold"] = all(
                pow(int.from_bytes(signed_header(path, member, rsa_bytes)[1], byteorder), exponent,
                    modulus) == encoded_digest(signed_header(path, member, rsa_bytes)[0], algorithm,
                                               rsa_bytes, encoding)
                for path in paths)
            result["candidate_modulus_hex"] = format(modulus, "x")
        return result
    finally:
        for value in values:
            value.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("updates", nargs="+", type=Path)
    parser.add_argument("--member", help="member name in a nested .avh ZIP, e.g. PROGRAM.DAT")
    parser.add_argument("--hash", choices=sorted(DER_PREFIX), default="sha256")
    parser.add_argument("--exponent", type=int, default=65537)
    parser.add_argument("--rsa-bytes", type=int, default=256)
    parser.add_argument("--byteorder", choices=("big", "little"), default="big")
    parser.add_argument("--encoding", choices=ENCODINGS, default="pkcs1_der")
    args = parser.parse_args()
    print(json.dumps(recover(args.updates, args.member, args.hash,
                             args.exponent, args.rsa_bytes, args.byteorder,
                             args.encoding), indent=2))


if __name__ == "__main__":
    main()
