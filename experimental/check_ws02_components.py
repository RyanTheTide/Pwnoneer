#!/usr/bin/env python3
"""Hash selected stock WS02 components from an owner-supplied Gemini ZIP.

The program checks partition boundaries and MD5s, extracts SquashFS files
into a temporary directory, and prints hashes. It saves no vendor bytes.
Requires the system's ``unsquashfs`` command.
"""

import argparse
import hashlib
import json
import struct
import subprocess
import tempfile
import zipfile
from pathlib import Path


COMPONENTS = {
    "spsdk2.": {
        "apple_carplay_server": "bin/apple_carplay_server",
        "libcarplay_plugin": "lib/libcarplay_plugin.so",
        "gocsdk": "bin/gocsdk",
        "libGbtsTask": "lib/libGbtsTask.so",
    },
    "spapp2.": {"libinitial": "technbwin/plugins/libinitial.so"},
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def inspect(package: Path) -> dict:
    with package.open("rb") as stream:
        package_hash = hashlib.file_digest(stream, "sha256").hexdigest()
    with zipfile.ZipFile(package) as archive:
        members = [name for name in archive.namelist()
                   if name.endswith("update/CUST_PIO.BIN")]
        if len(members) != 1:
            raise ValueError("expected one update/CUST_PIO.BIN member")
        image = archive.read(members[0])
    if image[:6] != b"GEMINI" or int.from_bytes(image[6:10], "little") != len(image):
        raise ValueError("invalid Gemini image header or size")
    version = image[0x40:0x60].split(b"\0", 1)[0].decode("ascii", "replace")
    parts = {}
    for offset in range(0xC80, 0x2000, 0x80):
        name = image[offset:offset + 32].split(b"\0", 1)[0].decode("ascii", "replace")
        if name not in COMPONENTS:
            continue
        start, size = struct.unpack_from("<II", image, offset + 0x44)
        begin, end = start + 1024, start + 1024 + size
        if end > len(image) or image[begin:begin + 4] != b"hsqs":
            raise ValueError(f"bad SquashFS partition: {name}")
        payload = image[begin:end]
        expected = image[offset + 0x20:offset + 0x40].decode("ascii", "strict")
        if hashlib.md5(payload).hexdigest() != expected:
            raise ValueError(f"partition MD5 mismatch: {name}")
        parts[name] = payload
    if set(parts) != set(COMPONENTS):
        raise ValueError("required WS02 partitions missing")
    hashes = {}
    with tempfile.TemporaryDirectory(prefix="ws02-components-") as folder:
        for part, files in COMPONENTS.items():
            squashfs = Path(folder) / (part.rstrip(".") + ".sqfs")
            squashfs.write_bytes(parts[part])
            for label, name in files.items():
                result = subprocess.run(["unsquashfs", "-cat", str(squashfs), name],
                                        capture_output=True, check=True)
                if not result.stdout:
                    raise ValueError(f"empty component: {part}/{name}")
                hashes[label] = sha256(result.stdout)
    return {
        "package_sha256": package_hash,
        "gemini_sha256": sha256(image),
        "gemini_bytes": len(image),
        "version": version,
        "partition_sha256": {part: sha256(data) for part, data in parts.items()},
        "component_sha256": hashes,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("official_zip", type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(args.official_zip), indent=2))


if __name__ == "__main__":
    main()
