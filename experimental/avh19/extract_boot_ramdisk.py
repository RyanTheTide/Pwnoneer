#!/usr/bin/env python3
"""Extract the stock Android boot ramdisk from the official AVH19 ZIP."""

import argparse
import hashlib
import struct
import zipfile
from pathlib import Path


ZIP_SHA256 = "da824e57d86763df4ccb15be1c9c60641a0baed3abbc3ef3ed79f3d62f2dfbee"
RAMDISK_SHA256 = "2d272c692f986afa788a33ab77b6c6beb1649c32989ebc1d6d0db7bec5d6e356"
MEMBER = "AVH19/BOOT/PJ190BOT.PRG"


def extract(archive: Path, output: Path) -> dict:
    if output.exists():
        raise FileExistsError(f"refusing to replace {output}")
    with archive.open("rb") as stream:
        zip_digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if zip_digest != ZIP_SHA256:
        raise ValueError("official AVH-Z9200DAB 1.07 ZIP hash mismatch")
    with zipfile.ZipFile(archive) as package:
        data = package.read(MEMBER)
    if len(data) < 1024 or data[:4] != bytes.fromhex("a55a5aa5"):
        raise ValueError("unexpected Pioneer boot PRG header")
    boot = data[512:]
    if boot[:8] != b"ANDROID!":
        raise ValueError("Android boot image magic missing at offset 512")
    kernel_size, ramdisk_size, page_size = (struct.unpack_from("<I", boot, offset)[0]
                                            for offset in (8, 16, 36))
    if page_size < 512 or page_size > 65536 or page_size & (page_size - 1):
        raise ValueError("invalid Android boot page size")
    start = page_size + (kernel_size + page_size - 1) // page_size * page_size
    ramdisk = boot[start:start + ramdisk_size]
    if len(ramdisk) != ramdisk_size or not ramdisk.startswith(b"\x1f\x8b\x08"):
        raise ValueError("boot ramdisk bounds or gzip magic invalid")
    digest = hashlib.sha256(ramdisk).hexdigest()
    if digest != RAMDISK_SHA256:
        raise ValueError("boot ramdisk SHA-256 mismatch")
    output.write_bytes(ramdisk)
    return {"ramdisk_bytes": len(ramdisk), "ramdisk_sha256": digest,
            "boot_page_bytes": page_size, "kernel_bytes": kernel_size}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("official_zip", type=Path)
    parser.add_argument("output_ramdisk", type=Path)
    args = parser.parse_args()
    print(extract(args.official_zip, args.output_ramdisk))


if __name__ == "__main__":
    main()
