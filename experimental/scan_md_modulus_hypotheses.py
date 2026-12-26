#!/usr/bin/env python3
"""Run the bounded exponent-3 MD header-signature hypothesis matrix."""

import argparse
import itertools
import json
from pathlib import Path

from recover_md_public_modulus import ENCODINGS, recover


def scan(paths: list[Path]) -> list[dict]:
    results = []
    for algorithm, encoding, byteorder in itertools.product(
            ("md5", "sha1", "sha256"), ENCODINGS, ("big", "little")):
        measured = recover(paths, None, algorithm, 3, 256, byteorder, encoding)
        results.append({key: measured[key] for key in
                        ("hash", "encoding", "exponent", "signature_byteorder",
                         "raw_gcd_bits", "candidate_modulus_bits",
                         "modulus_sized_candidate")})
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefixes", nargs="+", type=Path,
                        help="512-byte model-specific MD prefixes; at least two")
    args = parser.parse_args()
    print(json.dumps(scan(args.prefixes), indent=2))


if __name__ == "__main__":
    main()
