#!/usr/bin/env python3
"""Compare one MD update ZIP member with a direct MD file, read-only."""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path


CHUNK = 1024 * 1024


def file_sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def compare(zip_path: Path, member_name: str, direct_path: Path) -> dict:
    with zipfile.ZipFile(zip_path) as archive:
        bad = archive.testzip()
        if bad:
            raise ValueError(f"ZIP CRC failed: {bad}")
        member = archive.getinfo(member_name)
        if member.file_size != direct_path.stat().st_size:
            raise ValueError("MD program sizes differ")

        left_hash, right_hash = hashlib.sha256(), hashlib.sha256()
        left_tail, right_tail = hashlib.sha256(), hashlib.sha256()
        differences = [0, 0, 0]
        first_differences = []
        headers = [bytearray(), bytearray()]
        offset = 0
        with archive.open(member) as left, direct_path.open("rb") as right:
            while a := left.read(CHUNK):
                b = right.read(len(a))
                if len(b) != len(a):
                    raise ValueError("direct file ended early")
                left_hash.update(a)
                right_hash.update(b)
                if len(headers[0]) < 768:
                    headers[0].extend(a[:768 - len(headers[0])])
                    headers[1].extend(b[:768 - len(headers[1])])
                if offset + len(a) > 512:
                    start = max(0, 512 - offset)
                    left_tail.update(a[start:])
                    right_tail.update(b[start:])
                if a != b:
                    for index, (x, y) in enumerate(zip(a, b)):
                        if x == y:
                            continue
                        position = offset + index
                        differences[0 if position < 256 else 1 if position < 512 else 2] += 1
                        if len(first_differences) < 32:
                            first_differences.append(position)
                offset += len(a)
            if right.read(1):
                raise ValueError("direct file has extra bytes")
        for header in headers:
            if len(header) < 768 or header[:4] not in (b"20MD", b"23MD", b"24MD"):
                raise ValueError("invalid MD header")
            if int.from_bytes(header[12:16], "little") != offset:
                raise ValueError("MD length field mismatch")
    return {
        "zip_sha256": file_sha256(zip_path),
        "zip_member": member_name,
        "zip_crc_passed": True,
        "direct_file_sha256": file_sha256(direct_path),
        "bytes": offset,
        "left_model": headers[0][20:52].split(b"\0", 1)[0].decode("ascii", "replace"),
        "right_model": headers[1][20:52].split(b"\0", 1)[0].decode("ascii", "replace"),
        "left_family": headers[0][53:69].split(b"\0", 1)[0].decode("ascii", "replace"),
        "right_family": headers[1][53:69].split(b"\0", 1)[0].decode("ascii", "replace"),
        "left_member_sha256": left_hash.hexdigest(),
        "right_member_sha256": right_hash.hexdigest(),
        "left_tail_sha256_from_0x200": left_tail.hexdigest(),
        "right_tail_sha256_from_0x200": right_tail.hexdigest(),
        "tails_identical_from_0x200": left_tail.digest() == right_tail.digest(),
        "different_bytes_0x000_0x0ff": differences[0],
        "different_bytes_0x100_0x1ff": differences[1],
        "different_bytes_from_0x200": differences[2],
        "first_differing_offsets": first_differences,
        "left_block_0x200_0x2ff_sha256": hashlib.sha256(headers[0][512:768]).hexdigest(),
        "right_block_0x200_0x2ff_sha256": hashlib.sha256(headers[1][512:768]).hexdigest(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("update_zip", type=Path)
    parser.add_argument("zip_member")
    parser.add_argument("direct_update", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.update_zip, args.zip_member,
                             args.direct_update), indent=2))


if __name__ == "__main__":
    main()
