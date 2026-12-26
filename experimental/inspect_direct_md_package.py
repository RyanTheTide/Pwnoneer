#!/usr/bin/env python3
"""Hash a direct Pioneer .avh ZIP containing MD update members.

This reads the package and verifies ZIP CRCs. It does not extract, decrypt,
modify, or install any vendor firmware.
"""

import argparse
import json
import zipfile
from pathlib import Path

from inspect_nested_md_package import inspect_member, sha256


def inspect(package: Path) -> dict:
    with zipfile.ZipFile(package) as archive:
        bad = archive.testzip()
        if bad:
            raise ValueError(f"ZIP CRC failed: {bad}")
        members = [item for item in archive.infolist() if not item.is_dir()]
        if not members:
            raise ValueError("empty .avh ZIP")
        result = [inspect_member(archive, item) for item in members]
    return {
        "package_sha256": sha256(package),
        "package_bytes": package.stat().st_size,
        "package_format": "direct_avh_zip",
        "zip_crc_passed": True,
        "members": result,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("official_avh", type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(args.official_avh), indent=2))


if __name__ == "__main__":
    main()
