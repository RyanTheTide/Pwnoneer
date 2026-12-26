#!/usr/bin/env python3
"""Build an isolated W3000NEX 1.0.05 ARM guest from its exact stock ZIP.

The output contains vendor files and must remain outside this repository.
"""

import argparse
import gzip
import hashlib
import json
import os
import stat
import struct
import subprocess
import tempfile
import zipfile
from pathlib import Path


ZIP_SHA256 = "123359a9043064304b977096a26b0ac589acba9174b6526ccb74e189b66255c7"
MODULE_SHA256 = {
    "binder_linux.ko": "f4ffc3dd6d769a86160da9838d6491f6efe327c22ffc9f7ba044a826db5b3115",
    "e1000.ko": "426767257f259dbfcb9eab717881719d64b6c3fd2052118feb79100a667e0c0f",
}
PARTITIONS = ("rootfs2.", "spsdk2.", "spapp2.")

INIT = b"""#!/bin/sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
exec >/dev/ttyAMA0 2>&1
echo A5650_GUEST_BEGIN
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mkdir -p /tmp/sp/media/flash/nvm
/bin/busybox insmod /binder_linux.ko devices=binder
/bin/busybox insmod /e1000.ko
/bin/busybox mdev -s
/bin/busybox sleep 3
/bin/busybox ip link set eth0 down
/bin/busybox ip link set eth0 name wlan0
/bin/busybox ip link set lo up
/bin/busybox ip addr add 10.0.2.15/24 dev wlan0
/bin/busybox ip addr add 192.168.0.1/24 dev wlan0
/bin/busybox ip link set wlan0 up
export LD_LIBRARY_PATH=/usr/local/lib:/usr/local/qt/lib:/application/siba/lib:/lib
echo A5650_LOADER_FILES
/bin/busybox ls -l /lib/ld-linux-armhf.so.3 /lib/ld-2.30.so /usr/local/bin/apple_carplay_server
echo A5650_LOADER_LIST
/lib/ld-linux-armhf.so.3 --list /usr/local/bin/apple_carplay_server
/usr/local/bin/servicemanager >/tmp/sm.log 2>&1 &
/bin/busybox sleep 2
APPLE_AUTH_CACHE_PATH=/media/flash/nvm LD_PRELOAD=/cp_mfi_hf.so:/cp_mmio_hf.so /usr/local/bin/apple_carplay_server >/tmp/cp.log 2>&1 &
CP_PID=$!
/bin/busybox sleep 5
echo A5650_SERVICE_EARLY
/bin/busybox head -n 30 /tmp/cp.log
if kill -0 "$CP_PID" 2>/dev/null; then echo A5650_SERVICE_ALIVE; else wait "$CP_PID"; echo A5650_SERVICE_EXIT_$?; fi
LD_PRELOAD=/cp_start_hf.so /usr/local/bin/aacmd --help >/tmp/client.log 2>&1 &
/bin/busybox sleep 8
echo A5650_CLIENT_LOG
/bin/busybox grep 'A5650_' /tmp/client.log
echo A5650_SERVICE_LOG
/bin/busybox tail -n 40 /tmp/cp.log
/bin/busybox netstat -lntp
if /bin/busybox netstat -lnt | /bin/busybox grep -q ':7000 '; then echo A5650_RTSP_READY; else echo A5650_NO_LISTENER; fi
/bin/busybox sleep 4
echo A5650_POST_PROBE_LOG
/bin/busybox tail -n 55 /tmp/cp.log
if [ -f /tmp/a5650_marker ]; then echo A5650_MARKER_PRESENT; /bin/busybox cat /tmp/a5650_marker; else echo A5650_MARKER_ABSENT; fi
/bin/busybox netstat -lntp
/bin/busybox sleep 25
echo A5650_GUEST_END
/bin/busybox poweroff -f
"""


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def extract_partitions(package: Path, folder: Path) -> tuple[dict, dict]:
    with zipfile.ZipFile(package) as archive:
        image = archive.read("update/CUST_PIO.BIN")
    if image[:6] != b"GEMINI" or int.from_bytes(image[6:10], "little") != len(image):
        raise ValueError("invalid Gemini image")
    found = {}
    hashes = {}
    for offset in range(0xC80, 0x2000, 0x80):
        name = image[offset:offset + 32].split(b"\0", 1)[0].decode("ascii", "replace")
        if name not in PARTITIONS:
            continue
        start, length = struct.unpack_from("<II", image, offset + 0x44)
        data = image[start + 1024:start + 1024 + length]
        expected = image[offset + 0x20:offset + 0x40].decode("ascii")
        if len(data) != length or data[:4] != b"hsqs" or hashlib.md5(data).hexdigest() != expected:
            raise ValueError(f"invalid {name} partition")
        name_out = name.rstrip(".")
        squashfs = folder / (name_out + ".sqfs")
        squashfs.write_bytes(data)
        target = folder / name_out
        subprocess.run(["unsquashfs", "-d", str(target), str(squashfs)],
                       check=True, stdout=subprocess.DEVNULL)
        found[name] = target
        hashes[name] = hashlib.sha256(data).hexdigest()
    if set(found) != set(PARTITIONS):
        raise ValueError("required stock partitions missing")
    return found, hashes


def add_tree(entries: dict, source: Path, prefix: str) -> None:
    for directory, dirs, files in os.walk(source, followlinks=False):
        for item in sorted(dirs + files):
            path = Path(directory) / item
            name = (Path(prefix) / path.relative_to(source)).as_posix()
            mode = path.lstat().st_mode
            if path.is_symlink():
                data = os.readlink(path).encode()
            elif path.is_file():
                data = path.read_bytes()
            elif path.is_dir():
                data = b""
            else:
                continue
            entries[name] = (data, mode, 0, 0)


def pad(data: bytes) -> bytes:
    return data + b"\0" * (-len(data) % 4)


def row(name: str, data: bytes, mode: int, ino: int,
        major: int = 0, minor: int = 0) -> bytes:
    fields = [ino, mode, 0, 0, 1, 0, len(data), 0, 0,
              major, minor, len(name) + 1, 0]
    return (pad(b"070701" + b"".join(f"{value:08x}".encode() for value in fields)
                + name.encode() + b"\0") + pad(data))


def build(package: Path, binder: Path, e1000: Path,
          shims: Path, output: Path, allow_binder_rebuild: bool = False) -> dict:
    if digest(package) != ZIP_SHA256:
        raise ValueError("not the pinned W3000NEX 1.0.05 ZIP")
    module_hashes = {name: digest(path) for name, path in
                     (("binder_linux.ko", binder), ("e1000.ko", e1000))}
    for name, actual in module_hashes.items():
        if (actual != MODULE_SHA256[name] and
                not (name == "binder_linux.ko" and allow_binder_rebuild)):
            raise ValueError(f"guest kernel module hash mismatch: {name}")
    repository = Path(__file__).resolve().parents[2]
    if output.resolve().is_relative_to(repository):
        raise ValueError("guest image containing vendor files must stay outside the repository")
    if output.exists():
        raise FileExistsError(f"refusing to overwrite {output}")
    with tempfile.TemporaryDirectory(prefix="w3000-ws02-") as directory:
        parts, partition_hashes = extract_partitions(package, Path(directory))
        entries = {}
        add_tree(entries, parts["rootfs2."], "")
        for name in ("application", "tmp", "tmp/sp", "tmp/sp/usr",
                     "tmp/sp/usr/local", "tmp/sp/application",
                     "tmp/sp/application/siba", "tmp/sp/media",
                     "tmp/sp/media/flash", "tmp/sp/media/flash/nvm",
                     "home", "media", "mnt", "system", "var",
                     "dev", "proc", "sys"):
            entries.setdefault(name, (b"", stat.S_IFDIR | 0o755, 0, 0))
        add_tree(entries, parts["spsdk2."], "tmp/sp/usr/local")
        add_tree(entries, parts["spapp2."], "tmp/sp/application/siba")
        entries["dev/console"] = (b"", stat.S_IFCHR | 0o600, 5, 1)
        entries["binder_linux.ko"] = (binder.read_bytes(), stat.S_IFREG | 0o644, 0, 0)
        entries["e1000.ko"] = (e1000.read_bytes(), stat.S_IFREG | 0o644, 0, 0)
        for name in ("cp_mfi_hf.so", "cp_mmio_hf.so", "cp_start_hf.so"):
            entries[name] = ((shims / name).read_bytes(), stat.S_IFREG | 0o755, 0, 0)
        entries["init"] = (INIT, stat.S_IFREG | 0o755, 0, 0)
        raw = bytearray()
        for number, (name, (data, mode, major, minor)) in enumerate(entries.items(), 100000):
            raw += row(name, data, mode, number, major, minor)
        raw += row("TRAILER!!!", b"", 0, 100000 + len(entries))
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(gzip.compress(raw, compresslevel=1, mtime=0))
    return {
        "source_zip_sha256": ZIP_SHA256,
        "partition_sha256": partition_hashes,
        "guest_initrd_sha256": digest(output),
        "entries": len(entries),
        "guest_module_sha256": module_hashes,
        "binder_module_matches_pinned_build": module_hashes["binder_linux.ko"] == MODULE_SHA256["binder_linux.ko"],
        "guest_shim_sha256": {name: digest(shims / name)
                              for name in ("cp_mfi_hf.so", "cp_mmio_hf.so", "cp_start_hf.so")},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("official_zip", type=Path)
    parser.add_argument("--binder-module", type=Path, required=True)
    parser.add_argument("--e1000-module", type=Path, required=True)
    parser.add_argument("--allow-binder-rebuild", action="store_true",
                        help="try a separately built 32-bit Binder module and report its hash")
    parser.add_argument("--shims", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.official_zip, args.binder_module,
                           args.e1000_module, args.shims, args.output,
                           args.allow_binder_rebuild), indent=2))


if __name__ == "__main__":
    main()
