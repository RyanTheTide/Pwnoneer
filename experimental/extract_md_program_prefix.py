#!/usr/bin/env python3
"""Extract only the 512-byte 24MD program prefix from a nested official ZIP."""

import argparse
import hashlib
import json
import shutil
import tempfile
import zipfile
from pathlib import Path


def extract(package: Path, output: Path) -> dict:
    if output.exists():
        raise FileExistsError(f"refusing to replace {output}")
    with package.open("rb") as stream:
        package_sha256 = hashlib.file_digest(stream, "sha256").hexdigest()
    with zipfile.ZipFile(package) as outer:
        members = [name for name in outer.namelist() if name.lower().endswith(".avh")]
        if len(members) != 1:
            raise ValueError("expected exactly one nested .avh member")
        with tempfile.TemporaryFile() as temporary:
            with outer.open(members[0]) as source:
                shutil.copyfileobj(source, temporary)
            temporary.seek(0)
            with zipfile.ZipFile(temporary) as inner:
                with inner.open("PROGRAM.DAT") as program:
                    prefix = program.read(512)
    if len(prefix) != 512 or prefix[:4] != b"24MD":
        raise ValueError("nested program has no complete 24MD prefix")
    output.write_bytes(prefix)
    return {
        "package_sha256": package_sha256,
        "outer_avh_member": members[0],
        "prefix_sha256": hashlib.sha256(prefix).hexdigest(),
        "magic": "24MD",
        "model": prefix[20:52].split(b"\0")[0].decode("ascii", "replace"),
        "family": prefix[53:69].split(b"\0")[0].decode("ascii", "replace"),
        "bytes_written": len(prefix),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(extract(args.package, args.output), indent=2))


if __name__ == "__main__":
    main()
