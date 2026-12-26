#!/usr/bin/env python3
"""Extract a hash-pinned AVH18/19 or AVIC18/19/20 stock Android boot ramdisk."""

import argparse
import hashlib
import struct
import zipfile
from pathlib import Path


PROFILES = {
    "avh18-eu-z9100-1.08": {
        "zip_sha256": "6aa65f27a3e98d692bc5a4eee55836115ed42a371ccce861ee14727cd33bdb2e",
        "ramdisk_sha256": "646d4a7b84935600ab3d3c57a6701294a6e8877b82d5ab0b72a61c4ae5400ac0",
        "member": "AVH18/BOOT/PJ180BOT.PRG",
    },
    "avic19-z920-z720-1.07": {
        "zip_sha256": "2b3546b48dba97d6ddc86924593580ba9d14de49da2bc2a6bc5de3b60afe60aa",
        "ramdisk_sha256": "d70364fc2049a9ee80234419e3e0215f984fef59b71950b198cbd9275ed0f620",
        "member": "AVIC19/BOOT/PJ190BOT.PRG",
    },
    "avic18-z910-z710-1.06": {
        "zip_sha256": "dd6a603e362d0f0a83017f389cbacd9aead100570ffe50bc4821a63d7075e3fe",
        "ramdisk_sha256": "8aace323817adfa26ee99dd83bc9ab723eb64bc07ac34305f1f71d030d8828bf",
        "member": "AVIC18/BOOT/PJ180BOT.PRG",
    },
    "avh18-z9150-1.08": {
        "zip_sha256": "082d3bac28b3f9b590f1409a780027ffede1c90f116011d20d4d1441142632ff",
        "ramdisk_sha256": "646d4a7b84935600ab3d3c57a6701294a6e8877b82d5ab0b72a61c4ae5400ac0",
        "member": "AVH18/BOOT/PJ180BOT.PRG",
    },
    "avh19-z9200-1.07": {
        "zip_sha256": "da824e57d86763df4ccb15be1c9c60641a0baed3abbc3ef3ed79f3d62f2dfbee",
        "ramdisk_sha256": "2d272c692f986afa788a33ab77b6c6beb1649c32989ebc1d6d0db7bec5d6e356",
        "member": "AVH19/BOOT/PJ190BOT.PRG",
    },
    "avh19-z9250-1.07": {
        "zip_sha256": "a14b43d0a015b5a403532334afaecf86da3509cda3f90a0b0d12a49a948fcfb7",
        "ramdisk_sha256": "2d272c692f986afa788a33ab77b6c6beb1649c32989ebc1d6d0db7bec5d6e356",
        "member": "Firmware update for AVH-Z9250BT Ver1.07/Firmware/AVH19/BOOT/PJ190BOT.PRG",
    },
    "avic20-z930-1.06": {
        "zip_sha256": "e21213eb534f54038b282ba41c836c6dd05f1de7086a8e85a054e9900d45da78",
        "ramdisk_sha256": "80d1b99934482ce8186442b683b8fb36c5d5a08000c3cd6eaac1e15ce679bab0",
        "member": "AVIC20/BOOT/PJ200BOT.PRG",
    },
    "avic20-eu-zx30-1.06": {
        "zip_sha256": "30839443d09bfdf720f711a5e509cfbac38009727e6fffa258f478d575e7906f",
        "ramdisk_sha256": "80d1b99934482ce8186442b683b8fb36c5d5a08000c3cd6eaac1e15ce679bab0",
        "member": "AVIC20/BOOT/PJ200BOT.PRG",
    },
}


def extract(archive: Path, output: Path,
            profile_name: str = "avh19-z9200-1.07") -> dict:
    profile = PROFILES[profile_name]
    if output.exists():
        raise FileExistsError(f"refusing to replace {output}")
    with archive.open("rb") as stream:
        zip_digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if zip_digest != profile["zip_sha256"]:
        raise ValueError("official update ZIP hash mismatch for profile")
    with zipfile.ZipFile(archive) as package:
        data = package.read(profile["member"])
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
    if digest != profile["ramdisk_sha256"]:
        raise ValueError("boot ramdisk SHA-256 mismatch")
    output.write_bytes(ramdisk)
    return {"profile": profile_name, "ramdisk_bytes": len(ramdisk), "ramdisk_sha256": digest,
            "boot_page_bytes": page_size, "kernel_bytes": kernel_size}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("official_zip", type=Path)
    parser.add_argument("output_ramdisk", type=Path)
    parser.add_argument("--profile", choices=sorted(PROFILES),
                        default="avh19-z9200-1.07")
    args = parser.parse_args()
    print(extract(args.official_zip, args.output_ramdisk, args.profile))


if __name__ == "__main__":
    main()
