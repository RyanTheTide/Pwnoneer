#!/usr/bin/env python3
"""Compare official update ZIP members by SHA-256 without extracting them."""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path


def sha256_file(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def sha256_member(archive: zipfile.ZipFile, name: str) -> str:
    digest = hashlib.sha256()
    with archive.open(name) as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def compare(left: Path, right: Path) -> dict:
    with zipfile.ZipFile(left) as a, zipfile.ZipFile(right) as b:
        a_names = sorted(name for name in a.namelist() if not name.endswith("/"))
        b_names = sorted(name for name in b.namelist() if not name.endswith("/"))
        if a_names != b_names:
            raise ValueError("ZIP member names differ; compare matching files separately")
        entries = []
        for name in a_names:
            a_info, b_info = a.getinfo(name), b.getinfo(name)
            a_digest, b_digest = sha256_member(a, name), sha256_member(b, name)
            entries.append({"name": name, "bytes": a_info.file_size,
                            "left_sha256": a_digest, "right_sha256": b_digest,
                            "identical": (a_info.file_size == b_info.file_size and
                                          a_digest == b_digest)})
    return {"left_zip_sha256": sha256_file(left),
            "right_zip_sha256": sha256_file(right),
            "member_count": len(entries),
            "identical_member_count": sum(entry["identical"] for entry in entries),
            "all_members_identical": all(entry["identical"] for entry in entries),
            "members": entries}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left_zip", type=Path)
    parser.add_argument("right_zip", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.left_zip, args.right_zip), indent=2))


if __name__ == "__main__":
    main()
