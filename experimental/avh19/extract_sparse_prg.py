#!/usr/bin/env python3
"""Extract a Pioneer PRG's Android sparse ext4 payload from an official ZIP.

This reads the update and writes a local analysis image. It never modifies a
receiver or the source ZIP. Vendor firmware is not included in this project.
"""

import argparse
import hashlib
import struct
import zipfile
from pathlib import Path

PRG_HEADER = 0x200
SPARSE_MAGIC = 0xED26FF3A
RAW, FILL, SKIP, CRC32 = 0xCAC1, 0xCAC2, 0xCAC3, 0xCAC4
BUFFER = 1024 * 1024


def read_exact(src, size):
    data = src.read(size)
    if len(data) != size:
        raise ValueError(f"short input: expected {size} bytes, got {len(data)}")
    return data


def copy_exact(src, dst, size):
    while size:
        part = read_exact(src, min(size, BUFFER))
        dst.write(part)
        size -= len(part)


def extract(source_zip, member, output):
    if output.exists():
        raise FileExistsError(f"refusing to replace {output}")
    with zipfile.ZipFile(source_zip) as archive, archive.open(member) as src:
        pioneer = read_exact(src, PRG_HEADER)
        if pioneer[:4] != bytes.fromhex("a55a5aa5"):
            raise ValueError("missing Pioneer PRG header")
        header = read_exact(src, 28)
        magic, major, minor, head_size, chunk_head_size, block_size, blocks, chunks, _ = struct.unpack(
            "<IHHHHIIII", header
        )
        if magic != SPARSE_MAGIC or major != 1 or not 28 <= head_size <= 4096:
            raise ValueError("unsupported Android sparse header")
        if not 12 <= chunk_head_size <= 4096 or block_size not in (512, 1024, 2048, 4096, 8192, 16384, 32768, 65536):
            raise ValueError("unsupported sparse geometry")
        if not 0 < blocks <= 4_194_304 or not 0 < chunks <= 1_000_000:
            raise ValueError("sparse geometry exceeds analysis bounds")
        read_exact(src, head_size - 28)
        written_blocks = 0
        with output.open("xb") as dst:
            for _ in range(chunks):
                chunk = read_exact(src, chunk_head_size)
                kind, _, count, total_size = struct.unpack_from("<HHII", chunk)
                if total_size < chunk_head_size:
                    raise ValueError("invalid sparse chunk size")
                payload_size = total_size - chunk_head_size
                logical_size = count * block_size
                if count > blocks - written_blocks:
                    raise ValueError("sparse chunks exceed declared block count")
                if kind == RAW:
                    if payload_size != logical_size:
                        raise ValueError("RAW chunk length mismatch")
                    copy_exact(src, dst, logical_size)
                elif kind == FILL:
                    if payload_size != 4:
                        raise ValueError("FILL chunk length mismatch")
                    pattern = read_exact(src, 4)
                    full = pattern * (BUFFER // 4)
                    remaining = logical_size
                    while remaining:
                        n = min(remaining, len(full))
                        dst.write(full[:n])
                        remaining -= n
                elif kind == SKIP:
                    if payload_size != 0:
                        raise ValueError("SKIP chunk length mismatch")
                    dst.seek(logical_size, 1)
                elif kind == CRC32:
                    if payload_size != 4 or count != 0:
                        raise ValueError("CRC chunk length mismatch")
                    read_exact(src, 4)
                else:
                    raise ValueError(f"unknown sparse chunk type {kind:#x}")
                written_blocks += count
            if written_blocks != blocks:
                raise ValueError("sparse image ended before declared block count")
            dst.truncate(blocks * block_size)
        if src.read(1):
            raise ValueError("trailing PRG data after sparse image")
    with output.open("rb") as f:
        image_sha = hashlib.file_digest(f, "sha256").hexdigest()
    return {"bytes": blocks * block_size, "blocks": blocks, "chunks": chunks, "sha256": image_sha}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_zip", type=Path)
    parser.add_argument("output_image", type=Path)
    parser.add_argument("--member", default="AVH19/PLATFORM/PJ190PLT.PRG")
    args = parser.parse_args()
    print(extract(args.source_zip, args.member, args.output_image))


if __name__ == "__main__":
    main()
