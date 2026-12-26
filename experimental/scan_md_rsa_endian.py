#!/usr/bin/env python3
"""Test PKCS#1 v1.5 MD header signatures with both integer byte orders.

The two 512-byte prefixes must come from same-release model variants. A
large GCD is only a candidate; it needs independent key validation.
"""

import argparse
import itertools
import json
from pathlib import Path

from recover_md_public_modulus import Gmp, encoded_digest


def scan(paths: list[Path], exponent: int = 65537,
         algorithms: tuple[str, ...] = ("md5", "sha1", "sha256")) -> dict:
    prefixes = [path.read_bytes() for path in paths]
    if len(prefixes) != 2 or any(len(b) != 512 or
                                 b[:4] not in (b"20MD", b"23MD", b"24MD")
                                 for b in prefixes):
        raise ValueError("supply two complete 512-byte MD prefixes")
    library = Gmp()
    powers = {}
    rows = []
    try:
        for signature_order in ("big", "little"):
            values = []
            for data in prefixes:
                base = library.new(int.from_bytes(data[0x100:0x200],
                                                  signature_order))
                value = library.new()
                library.functions["pow_ui"](value.pointer(), base.pointer(), exponent)
                base.close()
                values.append(value)
            powers[signature_order] = values
        for algorithm, signature_order, message_order in itertools.product(
                algorithms, ("big", "little"), ("big", "little")):
            differences = []
            try:
                for data, power in zip(prefixes, powers[signature_order]):
                    encoded = encoded_digest(data[:256], algorithm, 256,
                                             "pkcs1_der").to_bytes(256, "big")
                    expected = library.new(int.from_bytes(encoded, message_order))
                    difference = library.new()
                    library.functions["sub"](difference.pointer(), power.pointer(),
                                             expected.pointer())
                    expected.close()
                    differences.append(difference)
                common = library.new()
                library.functions["gcd"](common.pointer(),
                                         differences[0].pointer(),
                                         differences[1].pointer())
                bits = int(library.functions["sizeinbase"](common.pointer(), 2))
                common.close()
            finally:
                for difference in differences:
                    difference.close()
            rows.append({"hash": algorithm,
                         "signature_byteorder": signature_order,
                         "encoded_message_byteorder": message_order,
                         "common_gcd_bits": bits,
                         "modulus_sized_candidate": bits >= 2040})
    finally:
        for values in powers.values():
            for value in values:
                value.close()
    return {"exponent": exponent, "encoding": "pkcs1_der",
            "signed_header_bytes": 256, "case_count": len(rows),
            "largest_common_gcd_bits": max(row["common_gcd_bits"] for row in rows),
            "modulus_sized_candidates": sum(row["modulus_sized_candidate"] for row in rows),
            "cases": rows}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefixes", type=Path, nargs=2)
    parser.add_argument("--exponent", type=int, default=65537)
    parser.add_argument("--hashes", nargs="+", choices=("md5", "sha1", "sha256"),
                        default=("md5", "sha1", "sha256"))
    args = parser.parse_args()
    print(json.dumps(scan(args.prefixes, args.exponent, tuple(args.hashes)),
                     indent=2))


if __name__ == "__main__":
    main()
