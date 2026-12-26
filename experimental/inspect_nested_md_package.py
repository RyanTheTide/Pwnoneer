#!/usr/bin/env python3
"""Hash a Pioneer nested .avh/MD update without retaining vendor members.

The outer ZIP and inner .avh ZIP are checked for CRC errors. The command
reports member hashes, model headers, payload hashes and a bounded entropy
sample. It does not decrypt the update or save an extracted program.
"""

import argparse
import collections
import hashlib
import json
import math
import shutil
import tempfile
import zipfile
from pathlib import Path


CHUNK = 1024 * 1024
MARKERS = (b"\x7fELF", b"hsqs", b"070701", b"CarPlay")


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inspect_member(archive: zipfile.ZipFile, member: zipfile.ZipInfo) -> dict:
    full = hashlib.sha256()
    tail = hashlib.sha256()
    header = bytearray()
    first_payload_mib = bytearray()
    hits = {marker.decode("latin1"): 0 for marker in MARKERS}
    overlap = b""
    offset = 0
    with archive.open(member) as stream:
        while block := stream.read(CHUNK):
            full.update(block)
            if len(header) < 768:
                header.extend(block[:768 - len(header)])
            if offset + len(block) > 512:
                tail.update(block[max(0, 512 - offset):])
            sample_start = max(0, 768 - offset)
            if sample_start < len(block) and len(first_payload_mib) < CHUNK:
                first_payload_mib.extend(block[sample_start:sample_start +
                                               CHUNK - len(first_payload_mib)])
            window = overlap + block
            for marker in MARKERS:
                start = 0
                while (position := window.find(marker, start)) >= 0:
                    if position + len(marker) > len(overlap):
                        hits[marker.decode("latin1")] += 1
                    start = position + 1
            overlap = block[-7:]
            offset += len(block)
    if len(header) != 768 or header[:2] not in (b"20", b"23", b"24") or header[2:4] != b"MD":
        raise ValueError(f"invalid MD header: {member.filename}")
    if int.from_bytes(header[12:16], "little") != member.file_size or offset != member.file_size:
        raise ValueError(f"member size mismatch: {member.filename}")
    sample = first_payload_mib
    counts = collections.Counter(sample)
    entropy = -sum((count / len(sample)) * math.log2(count / len(sample))
                   for count in counts.values()) if sample else None
    return {
        "name": member.filename,
        "bytes": offset,
        "sha256": full.hexdigest(),
        "magic": header[:4].decode("ascii"),
        "model": header[20:52].split(b"\0", 1)[0].decode("ascii", "replace"),
        "family": header[53:69].split(b"\0", 1)[0].decode("ascii", "replace"),
        "version_field_hex": header[0x48:0x4e].hex(),
        "header_512_sha256": hashlib.sha256(header[:512]).hexdigest(),
        "block_0x200_0x300_sha256": hashlib.sha256(header[0x200:0x300]).hexdigest(),
        "bytes_after_0x200_sha256": tail.hexdigest(),
        "first_payload_mib_entropy_bits_per_byte": round(entropy, 6) if entropy else None,
        "raw_marker_hits": hits,
    }


def inspect(package: Path) -> dict:
    package_hash = sha256(package)
    with zipfile.ZipFile(package) as outer:
        bad = outer.testzip()
        if bad:
            raise ValueError(f"outer ZIP CRC failed: {bad}")
        members = [entry for entry in outer.infolist()
                   if not entry.is_dir() and entry.filename.lower().endswith(".avh")]
        if len(members) != 1:
            raise ValueError("expected exactly one nested .avh member")
        entry = members[0]
        with tempfile.TemporaryFile() as temp:
            with outer.open(entry) as source:
                shutil.copyfileobj(source, temp)
            temp.seek(0)
            outer_avh_hash = hashlib.file_digest(temp, "sha256").hexdigest()
            temp.seek(0)
            with zipfile.ZipFile(temp) as inner:
                bad = inner.testzip()
                if bad:
                    raise ValueError(f"inner ZIP CRC failed: {bad}")
                result = [inspect_member(inner, item) for item in inner.infolist()
                          if not item.is_dir()]
    return {
        "package_sha256": package_hash,
        "outer_avh_name": entry.filename,
        "outer_avh_bytes": entry.file_size,
        "outer_avh_sha256": outer_avh_hash,
        "outer_and_inner_zip_crc_passed": True,
        "members": result,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("official_zip", type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(args.official_zip), indent=2))


if __name__ == "__main__":
    main()
