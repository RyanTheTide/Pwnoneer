#!/usr/bin/env python3
"""Test bounded exponent-3 RSA header-signature conventions on MD prefixes.

This only measures gcd(signature^3 - encoded_hash(header_slice)) for two
model-specific 512-byte prefixes. A large common factor may include a
small multiple of an RSA modulus; it is a lead, not a recovered key.
"""

import argparse
import itertools
import json
import math
from pathlib import Path

from recover_md_public_modulus import ENCODINGS, encoded_digest


HEADER_ENDS = (0x4E, 0x50, 0x60, 0x80, 0xCE, 0x100)


def scan(paths: list[Path]) -> dict:
    prefixes = [path.read_bytes() for path in paths]
    if (len(prefixes) != 2 or any(len(data) != 512 or
                                  data[:4] not in (b"20MD", b"23MD", b"24MD")
                                  for data in prefixes)):
        raise ValueError("supply two complete MD program prefixes")
    rows = []
    for end, algorithm, encoding, order in itertools.product(
            HEADER_ENDS, ("md5", "sha1", "sha256"), ENCODINGS,
            ("big", "little")):
        differences = []
        for data in prefixes:
            signature = int.from_bytes(data[0x100:0x200], order)
            encoded = encoded_digest(data[:end], algorithm, 256, encoding)
            differences.append(signature ** 3 - encoded)
        bits = math.gcd(*differences).bit_length()
        rows.append({"header_end_hex": hex(end), "hash": algorithm,
                     "encoding": encoding, "signature_byteorder": order,
                     "common_gcd_bits": bits,
                     # The GCD may be an integer multiple of the true
                     # 2048-bit modulus. A small cofactor must not hide a
                     # valid shared-key signal in synthetic controls.
                     "modulus_sized_candidate": bits >= 2040,
                     "candidate_could_include_cofactor": bits > 2048})
    return {"exponent": 3, "case_count": len(rows),
            "largest_common_gcd_bits": max(row["common_gcd_bits"] for row in rows),
            "modulus_sized_candidates": sum(row["modulus_sized_candidate"] for row in rows),
            "cases": rows}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefixes", type=Path, nargs=2)
    args = parser.parse_args()
    print(json.dumps(scan(args.prefixes), indent=2))


if __name__ == "__main__":
    main()
