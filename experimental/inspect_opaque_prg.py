#!/usr/bin/env python3
"""Stream a raw Pioneer PRG for bounded entropy and plaintext markers."""

import argparse
import collections
import hashlib
import json
import math
import zlib
from pathlib import Path


MARKERS = {
    "elf": b"\x7fELF",
    "squashfs": b"hsqs",
    "cpio_070701": b"070701",
    "gzip_1f8b08": b"\x1f\x8b\x08",
    "20md": b"20MD",
    "24md": b"24MD",
    "carplay_ascii": b"CarPlay",
}
SAMPLE_BYTES = 1024 * 1024


def entropy(sample: bytes) -> float:
    counts = collections.Counter(sample)
    return -sum((count / len(sample)) * math.log2(count / len(sample))
                for count in counts.values())


def inspect(path: Path) -> dict:
    size = path.stat().st_size
    if size < SAMPLE_BYTES:
        raise ValueError("PRG is too short for three bounded MiB samples")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    samples = {}
    with path.open("rb") as stream:
        for label, offset in (("first", 0), ("middle", size // 2),
                              ("last", size - SAMPLE_BYTES)):
            stream.seek(offset)
            samples[label] = round(entropy(stream.read(SAMPLE_BYTES)), 6)
    offsets = {name: [] for name in MARKERS}
    carry = b""
    position = 0
    with path.open("rb") as stream:
        while chunk := stream.read(SAMPLE_BYTES):
            data = carry + chunk
            start = position - len(carry)
            for name, marker in MARKERS.items():
                cursor = 0
                while (index := data.find(marker, cursor)) >= 0:
                    absolute = start + index
                    if absolute >= 0 and (not offsets[name] or absolute > offsets[name][-1]):
                        offsets[name].append(absolute)
                    cursor = index + 1
            carry = data[-(max(len(value) for value in MARKERS.values()) - 1):]
            position += len(chunk)
    gzip_decodable = []
    with path.open("rb") as stream:
        for offset in offsets["gzip_1f8b08"]:
            stream.seek(offset)
            prefix = stream.read(65536)
            try:
                decoded = zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(prefix)
                if decoded:
                    gzip_decodable.append(offset)
            except zlib.error:
                pass
    with path.open("rb") as stream:
        first_16_hex = stream.read(16).hex()
    return {"bytes": size, "sha256": digest, "first_16_hex": first_16_hex,
            "size_mod_16": size % 16, "entropy_bits_per_byte": samples,
            "marker_counts": {name: len(values) for name, values in offsets.items()},
            "gzip_decodable_prefix_offsets": gzip_decodable}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prg", type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(args.prg), indent=2))


if __name__ == "__main__":
    main()
