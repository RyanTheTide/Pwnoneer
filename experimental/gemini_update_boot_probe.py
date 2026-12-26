#!/usr/bin/env python3
"""Offline-only modified-update boot marker for exact Gemini profiles.

Builds a private temporary Gemini update, verifies modeled integrity fields,
recarves rootfs2 from it, and compares stock/modified ARM init boots.
The modified ZIP and all vendor filesystem bytes are deleted on exit.
This does not establish physical update acceptance or receiver persistence.
"""

import argparse
import gzip
import hashlib
import json
import os
import shutil
import struct
import subprocess
import tempfile
import zipfile
import zlib
from pathlib import Path

if __package__:
    from .verify_gemini_update import CHUNK, SALT, inspect, qt5_text_from_digest, script_checks
else:
    from verify_gemini_update import CHUNK, SALT, inspect, qt5_text_from_digest, script_checks


KERNEL_SHA256 = "1ae18b60e4720ef744afac6fb51d18a1cd377521072dab55772c2fc09ed290d4"
ROOTFS_ENTRY = 0xE00
PROFILES = {
    "a5650-ws02-1.1.00": {
        "model": "DMH-A5650BT", "soc_version": "PIO_WS02_1.1.00",
        "zip_sha256": "f0a30797fe171c4d2a0bcc2cbad094b86690c7a4757d46c10a39b200ad6cf1af",
        "bin_sha256": "0d68b382775c21079d3a1768c7e08ec2dcffb9b102c1aee5b04faee38a8c1486",
        "marker_label": "A5650_UPDATE_GUEST_UID",
    },
    "ap6650-ws05-3.1.16": {
        "model": "DMH-AP6650BT", "soc_version": "PIO_WS05_3.1.16",
        "zip_sha256": "349d8fa2848dd8aa99775b4f102da622a4eee82ed0a750b47d74a66d42a687a5",
        "bin_sha256": "44b00b9e59ce6c61f398dc05b3c02d2a0bb8423b86752dae28cd42c8b3a9def1",
        "marker_label": "AP6650_UPDATE_GUEST_UID",
    },
    "pf97-ws05-3.1.16": {
        "model": "SPH-PF97BT", "soc_version": "PIO_WS05_3.1.16",
        "zip_sha256": "69920ed50bdad18c22ff115d5f9bbf5f86419eee029c2e7750f6daa6f8ef4e23",
        "bin_sha256": "44b00b9e59ce6c61f398dc05b3c02d2a0bb8423b86752dae28cd42c8b3a9def1",
        "marker_label": "PF97_UPDATE_GUEST_UID",
    },
    "da77-ws02-1.1.08": {
        "model": "SPH-DA77DAB", "soc_version": "PIO_WS02_1.1.08",
        "zip_sha256": "ee9be5e5a893dd176f0dfed58cc8376f0062ba5b19542e998e47e20131007d6d",
        "bin_sha256": "3a44761785bb3638480e8f47a0726d844968298c252988b1c080c2f3f86cc202",
        "marker_label": "DA77_UPDATE_GUEST_UID",
    },
    "w3000-ws02-1.1.08": {
        "model": "DMH-W3000NEX", "soc_version": "PIO_WS02_1.1.08",
        "zip_sha256": "1997a3b821d2934d95d986fce913bd5f56787ca8a2b4ab627c2434d5be87ee0e",
        "bin_sha256": "3a44761785bb3638480e8f47a0726d844968298c252988b1c080c2f3f86cc202",
        "marker_label": "W3000_UPDATE_GUEST_UID",
    },
    "w3050-ws02-1.1.08": {
        "model": "DMH-W3050NEX", "soc_version": "PIO_WS02_1.1.08",
        "zip_sha256": "4b232ab09238e48cc80f923fa95f57f7e524913e6bddcb2c33d3e4ce978cfb73",
        "bin_sha256": "3a44761785bb3638480e8f47a0726d844968298c252988b1c080c2f3f86cc202",
        "marker_label": "W3050_UPDATE_GUEST_UID",
    },
}
GUEST_INIT = """#!/bin/sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
exec >/dev/ttyAMA0 2>&1
echo {marker_prefix}_UPDATE_GUEST_WRAPPER
/bin/busybox mkdir -p /tmp
exec /sbin/init
"""


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def squashfs_from_image(image: bytes, root: Path) -> tuple[int, int, Path]:
    root.mkdir(parents=True, exist_ok=True)
    if image[ROOTFS_ENTRY:ROOTFS_ENTRY + 32].split(b"\0", 1)[0] != b"rootfs2.":
        raise ValueError("rootfs2 partition table position changed")
    offset, size = struct.unpack_from("<II", image, ROOTFS_ENTRY + 0x44)
    start = offset + 1024
    if start + size > len(image) or image[start:start + 4] != b"hsqs":
        raise ValueError("rootfs2 bounds or SquashFS magic invalid")
    output = root / "rootfs.sqfs"
    output.write_bytes(image[start:start + size])
    return offset, size, output


def patch_rootfs(stock: Path, output: Path, work: Path,
                 marker_label: str, mkfs_time: int) -> None:
    work.mkdir(parents=True, exist_ok=True)
    tree = work / "tree"
    if not tree.exists():
        subprocess.run(["unsquashfs", "-d", str(tree), str(stock)],
                       check=True, capture_output=True)
    boot = tree / "etc/init.d/rcS"
    source = boot.read_text()
    anchor = "mdev -s\n"
    if source.count(anchor) != 1:
        raise ValueError("stock rcS marker location changed")
    if marker_label not in source:
        original_time = boot.stat().st_mtime_ns
        patch = (f'printf "{marker_label}=%s\\n" "$(id -u)" > '
                 '/tmp/pwnoneer_update_boot_marker\n'
                 'cat /tmp/pwnoneer_update_boot_marker > /dev/console\n')
        boot.write_text(source.replace(anchor, anchor + patch))
        os.utime(boot, ns=(original_time, original_time))
    if output.exists():
        output.unlink()
    subprocess.run(["mksquashfs", str(tree), str(output), "-comp", "lzo",
                    "-Xcompression-level", "9", "-b", "32768", "-noappend",
                    "-no-exports", "-no-tailends", "-all-root", "-mkfs-time", str(mkfs_time),
                    "-processors", "2"], check=True, capture_output=True)


def rebuild_update(stock_image: bytes, replacement: bytes) -> tuple[bytes, bytes, int]:
    image = bytearray(stock_image)
    offset, size = struct.unpack_from("<II", image, ROOTFS_ENTRY + 0x44)
    if len(replacement) > size:
        raise ValueError("patched rootfs exceeds stock partition payload size")
    replacement = replacement.ljust(size, b"\0")
    begin = offset + 1024
    original = bytes(image[begin:begin + size])
    if original == replacement:
        raise ValueError("rootfs was not modified")
    scripts, _ = script_checks(image)
    main = next(script for script in scripts if script["name"] == "main update script")
    script_start = main["offset"] + 64
    script_end = script_start + main["payload_bytes"]
    script = bytes(image[script_start:script_end])
    changed_chunks = 0
    for index in range((size + CHUNK - 1) // CHUNK):
        length = min(CHUNK, size - index * CHUNK)
        old = hashlib.md5(original[index * CHUNK:index * CHUNK + length]).hexdigest().encode()
        new = hashlib.md5(replacement[index * CHUNK:index * CHUNK + length]).hexdigest().encode()
        if script.count(old) != 1:
            raise ValueError(f"rootfs chunk {index} has no unique script literal")
        script = script.replace(old, new)
        changed_chunks += old != new
    if len(script) != main["payload_bytes"]:
        raise AssertionError("fixed-width script digest replacement changed length")
    image[begin:begin + size] = replacement
    image[ROOTFS_ENTRY + 0x20:ROOTFS_ENTRY + 0x40] = hashlib.md5(replacement).hexdigest().encode()
    image[script_start:script_end] = script
    header = bytearray(image[main["offset"]:main["offset"] + 64])
    header[24:28] = struct.pack(">I", zlib.crc32(script) & 0xFFFFFFFF)
    header[4:8] = bytes(4)
    header[4:8] = struct.pack(">I", zlib.crc32(header) & 0xFFFFFFFF)
    image[main["offset"]:main["offset"] + 64] = header
    image[0xEA:0x10A] = hashlib.md5(image[0x400:]).hexdigest().encode()
    raw_digest = hashlib.md5(image).digest()
    if b"\0" in raw_digest:
        raise ValueError("modified image MD5 contains NUL; rebuild with another SquashFS timestamp")
    companion = hashlib.md5((SALT + qt5_text_from_digest(raw_digest)).encode()).hexdigest()
    return bytes(image), (companion + "\n").encode(), changed_chunks


def private_zip(path: Path, image: bytes, companion: bytes) -> None:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED,
                         compresslevel=1) as archive:
        for name, data in (("update/CUST_PIO.BIN", image),
                           ("update/CUST_PIO.md5", companion)):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED,
                             compresslevel=1)


def guest_initrd(squashfs: Path, output: Path, tree: Path,
                 marker_prefix: str) -> str:
    subprocess.run(["unsquashfs", "-d", str(tree), str(squashfs)],
                   check=True, capture_output=True)
    init = tree / "init"
    if not init.is_symlink() or init.readlink() != Path("bin/init"):
        raise ValueError("stock /init link changed")
    init.unlink()  # Guest-only wrapper; retain the stock /bin/init bytes.
    init.write_text(GUEST_INIT.format(marker_prefix=marker_prefix))
    init.chmod(0o755)
    entries = [Path("."), *sorted((path.relative_to(tree) for path in tree.rglob("*")),
                                 key=lambda path: (len(path.parts), str(path)))]
    for entry in reversed(entries):
        os.utime(tree / entry, (0, 0), follow_symlinks=False)
    names = b"\0".join(str(entry).encode() for entry in entries) + b"\0"
    packed = subprocess.run(["cpio", "--null", "-o", "-H", "newc",
                             "--reproducible", "--owner=0:0"], cwd=tree,
                            input=names, check=True, capture_output=True)
    output.write_bytes(gzip.compress(packed.stdout, 1))
    return sha256(output)


def run_guest(kernel: Path, initrd: Path, log: Path,
              marker: str) -> tuple[bool, bool]:
    command = ["qemu-system-arm", "-M", "virt,highmem=off", "-cpu", "cortex-a15",
               "-m", "512M", "-kernel", str(kernel), "-initrd", str(initrd),
               "-append", "console=ttyAMA0 rdinit=/init", "-netdev",
               "user,id=n0,restrict=on", "-device", "e1000,netdev=n0",
               "-display", "none", "-monitor", "none", "-serial", "stdio",
               "-serial", "null", "-no-reboot"]
    try:
        process = subprocess.run(command, capture_output=True, timeout=15)
        data = process.stdout + process.stderr
        timed_out = False
    except subprocess.TimeoutExpired as error:
        data = (error.stdout or b"") + (error.stderr or b"")
        timed_out = True
    log.write_bytes(data)
    text = data.decode("utf-8", "replace")
    return marker in text, timed_out


def probe(profile_name: str, source_zip: Path, kernel: Path, stock_log: Path,
          modified_log: Path, result: Path) -> dict:
    profile = PROFILES[profile_name]
    if sha256(source_zip) != profile["zip_sha256"] or sha256(kernel) != KERNEL_SHA256:
        raise ValueError("official model update or ARM kernel hash mismatch")
    stock_check = inspect(source_zip)
    if (stock_check["gemini_sha256"] != profile["bin_sha256"] or
            stock_check["version"] != profile["soc_version"] or
            not stock_check["modeled_stock_checks_match"]):
        raise ValueError("official Gemini image identity or stock checks changed")
    with tempfile.TemporaryDirectory(prefix="gemini-update-probe-") as directory:
        work = Path(directory)
        with zipfile.ZipFile(source_zip) as archive:
            members = [name for name in archive.namelist() if name.endswith("CUST_PIO.BIN")]
            if len(members) != 1:
                raise ValueError("expected exactly one CUST_PIO.BIN")
            stock_image = archive.read(members[0])
        _, size, stock_rootfs = squashfs_from_image(stock_image, work)
        rebuilt_rootfs = work / "rebuilt-rootfs.sqfs"
        for mkfs_time in range(32):
            patch_rootfs(stock_rootfs, rebuilt_rootfs, work / "patch",
                         profile["marker_label"], mkfs_time)
            try:
                modified_image, companion, changed_chunks = rebuild_update(
                    stock_image, rebuilt_rootfs.read_bytes())
                break
            except ValueError as error:
                if "MD5 contains NUL" not in str(error):
                    raise
        else:
            raise ValueError("could not build a NUL-free private update in 32 timestamp trials")
        modified_zip = work / "OFFLINE_ONLY_DO_NOT_FLASH.zip"
        private_zip(modified_zip, modified_image, companion)
        checks = inspect(modified_zip)
        if not checks["modeled_stock_checks_match"] or changed_chunks != 2:
            raise ValueError("modified image failed modeled update checks")
        _, _, recarved = squashfs_from_image(modified_image, work / "recarved")
        if recarved.read_bytes() != rebuilt_rootfs.read_bytes().ljust(size, b"\0"):
            raise AssertionError("recarved rootfs differs from rebuilt bytes")
        stock_initrd = work / "stock-initrd.cpio.gz"
        modified_initrd = work / "modified-initrd.cpio.gz"
        marker_prefix = profile["marker_label"].split("_UPDATE_GUEST_UID", 1)[0]
        stock_initrd_sha = guest_initrd(stock_rootfs, stock_initrd,
                                       work / "stock-guest", marker_prefix)
        modified_initrd_sha = guest_initrd(recarved, modified_initrd,
                                          work / "modified-guest", marker_prefix)
        marker = profile["marker_label"] + "=0"
        stock_marker, stock_timeout = run_guest(kernel, stock_initrd, stock_log, marker)
        modified_marker, modified_timeout = run_guest(kernel, modified_initrd,
                                                      modified_log, marker)
        if stock_marker or not modified_marker:
            raise ValueError("stock/modified ARM boot marker differential failed")
        report = {
            "profile": profile_name, "model": profile["model"],
            "soc_version": profile["soc_version"],
            "official_zip_sha256": profile["zip_sha256"],
            "official_gemini_sha256": profile["bin_sha256"],
            "modified_gemini_sha256": hashlib.sha256(modified_image).hexdigest(),
            "modified_rootfs_sha256": sha256(recarved),
            "modified_zip_retained": False,
            "modeled_update_checks_match": checks["modeled_stock_checks_match"],
            "partition_md5_matches": checks["partition_md5_matches"],
            "partition_count": checks["partition_count"],
            "chunk_literals_matched": checks["chunk_literals_matched"],
            "chunk_count": checks["chunk_count"],
            "rootfs_changed_chunks": changed_chunks,
            "rootfs_mkfs_time": mkfs_time,
            "stock_guest_initrd_sha256": stock_initrd_sha,
            "modified_guest_initrd_sha256": modified_initrd_sha,
            "stock_guest_marker": stock_marker,
            "modified_guest_uid0_marker": modified_marker,
            "stock_guest_timed_out": stock_timeout,
            "modified_guest_timed_out": modified_timeout,
            "physical_update_or_persistence_proved": False,
        }
        result.write_text(json.dumps(report, indent=2) + "\n")
        return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=sorted(PROFILES), required=True)
    parser.add_argument("--official-zip", type=Path, required=True)
    parser.add_argument("--kernel", type=Path, required=True)
    parser.add_argument("--stock-log", type=Path, required=True)
    parser.add_argument("--modified-log", type=Path, required=True)
    parser.add_argument("--result", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(probe(args.profile, args.official_zip, args.kernel,
                           args.stock_log, args.modified_log, args.result), indent=2))


if __name__ == "__main__":
    main()
