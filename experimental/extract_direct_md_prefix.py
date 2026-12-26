#!/usr/bin/env python3
"""Extract a bounded 20MD/23MD/24MD prefix from a direct Pioneer ZIP or .avh.

Only the first 512 program bytes are written. This does not decrypt firmware.
"""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path


def extract(package: Path, output: Path) -> dict:
    if output.exists():
        raise FileExistsError(f"refusing to replace {output}")
    with package.open("rb") as stream:
        package_hash = hashlib.file_digest(stream, "sha256").hexdigest()
    if zipfile.is_zipfile(package):
        with zipfile.ZipFile(package) as archive:
            members = [entry for entry in archive.infolist()
                       if not entry.is_dir() and entry.filename.lower().endswith(".avh")]
            if len(members) != 1:
                raise ValueError("expected exactly one direct .avh member")
            member = members[0]
            with archive.open(member) as stream:
                prefix = stream.read(512)
            program_bytes = member.file_size
            member_name = member.filename
    else:
        with package.open("rb") as stream:
            prefix = stream.read(512)
        program_bytes = package.stat().st_size
        member_name = None
    if (len(prefix) != 512 or prefix[:2] not in (b"20", b"23", b"24")
            or prefix[2:4] != b"MD"
            or int.from_bytes(prefix[12:16], "little") != program_bytes):
        raise ValueError("invalid or incomplete direct MD program")
    output.write_bytes(prefix)
    return {
        "package_sha256": package_hash,
        "member": member_name,
        "program_bytes": program_bytes,
        "prefix_sha256": hashlib.sha256(prefix).hexdigest(),
        "magic": prefix[:4].decode("ascii"),
        "model": prefix[20:52].split(b"\0")[0].decode("ascii", "replace"),
        "family": prefix[53:69].split(b"\0")[0].decode("ascii", "replace"),
        "bytes_written": len(prefix),
        "zip_crc_checked": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(extract(args.package, args.output), indent=2))


if __name__ == "__main__":
    main()
