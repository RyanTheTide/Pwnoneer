#!/usr/bin/env python3
"""Build a minimal ARM initramfs for read-only AVH19 userspace bring-up.

Supply a static ARM BusyBox and modules built for the kernel passed to the
runner. The output contains neither Pioneer firmware nor a shell payload.
"""

import argparse
import gzip
import hashlib
import stat
import struct
from pathlib import Path

MODULES = (
    "virtio_mmio", "virtio_blk", "crc16", "crc32c_generic", "libcrc32c",
    "mbcache", "jbd2", "ext4", "e1000",
)

INIT = b'''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
exec >/dev/ttyAMA0 2>&1
echo AVH19_GUEST_BEGIN
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
for module in virtio_mmio virtio_blk crc16 crc32c_generic libcrc32c mbcache jbd2 ext4 e1000; do
    /bin/busybox insmod /mods/$module.ko
done
/bin/busybox mdev -s
/bin/busybox ip link set eth0 down
/bin/busybox ip link set eth0 name wlan0
/bin/busybox ip link set lo up
/bin/busybox ip addr add 10.0.2.15/24 dev wlan0
/bin/busybox ip addr add 192.168.0.1/24 dev wlan0
/bin/busybox ip link set wlan0 up
/bin/busybox mount -t ext4 -o ro /dev/vda /system
if [ $? -eq 0 ]; then echo AVH19_SYSTEM_MOUNTED; else echo AVH19_SYSTEM_MOUNT_FAILED; /bin/busybox poweroff -f; fi
/bin/busybox insmod /mods/binder_linux.ko devices=binder
LD_LIBRARY_PATH=/system/lib /system/bin/servicemanager >/tmp/avh19-sm.log 2>&1 &
SM_PID=$!
/bin/busybox sleep 2
if kill -0 "$SM_PID" 2>/dev/null; then echo AVH19_SM_ALIVE; else wait "$SM_PID"; echo AVH19_SM_EXIT_$?; fi
LD_LIBRARY_PATH=/system/lib /system/bin/connectmanager >/tmp/avh19-cm.log 2>&1 &
CM_PID=$!
/bin/busybox sleep 2
if kill -0 "$CM_PID" 2>/dev/null; then echo AVH19_CM_ALIVE; else wait "$CM_PID"; echo AVH19_CM_EXIT_$?; fi
LD_LIBRARY_PATH=/system/lib /system/bin/DIOPlayer >/tmp/avh19-dio.log 2>&1 &
DIO_PID=$!
/bin/busybox sleep 10
if kill -0 "$DIO_PID" 2>/dev/null; then echo AVH19_DIO_ALIVE; else wait "$DIO_PID"; echo AVH19_DIO_EXIT_$?; fi
echo AVH19_DIO_PROC
/bin/busybox grep '^State:' /proc/$DIO_PID/status 2>/dev/null
/bin/busybox grep -E '/system/(bin/DIOPlayer|lib/libdioserver.so|lib/libairplay.so)' /proc/$DIO_PID/maps 2>/dev/null
if [ -n "$SP_PID" ]; then
    echo AVH19_SP_PROC
    /bin/busybox grep '^State:' /proc/$SP_PID/status 2>/dev/null
    /bin/busybox grep -E '/system/(bin/SMARTPHONEPlayer|lib/libiosmgr.so)' /proc/$SP_PID/maps 2>/dev/null
fi
echo AVH19_BINDER_SERVICES
LD_LIBRARY_PATH=/system/lib /bin/busybox timeout 3 /system/bin/service check SMP_DeviceService 2>&1
LD_LIBRARY_PATH=/system/lib /bin/busybox timeout 3 /system/bin/service check DIOPlayer 2>&1
echo AVH19_SP_LOG
/bin/busybox tail -n 30 /tmp/avh19-sp.log 2>/dev/null
echo AVH19_LISTENERS
/bin/busybox netstat -lntp
echo AVH19_GUEST_END
/bin/busybox poweroff -f
'''

PLATFORM_DEPS_START = b'''/bin/busybox mkdir -p /data /extdata /cache
/bin/busybox mount -t tmpfs tmpfs /data
/bin/busybox mount -t tmpfs tmpfs /extdata
/bin/busybox mount -t tmpfs tmpfs /cache
/bin/busybox mkdir -p /data/system /data/misc /data/data /data/property /extdata/log
if /bin/busybox grep -q 'tmpfs /data tmpfs' /proc/mounts &&
   /bin/busybox grep -q 'tmpfs /extdata tmpfs' /proc/mounts &&
   /bin/busybox grep -q 'tmpfs /cache tmpfs' /proc/mounts; then echo AVH19_TMPFS_READY; fi
LD_LIBRARY_PATH=/system/lib /system/bin/DataManager >/tmp/avh19-data.log 2>&1 &
DATA_PID=$!
/bin/busybox sleep 1
if kill -0 "$DATA_PID" 2>/dev/null; then echo AVH19_DATA_ALIVE; else wait "$DATA_PID"; echo AVH19_DATA_EXIT_$?; fi
LD_LIBRARY_PATH=/system/lib /system/bin/SettingServer >/tmp/avh19-setting.log 2>&1 &
SETTING_PID=$!
/bin/busybox sleep 1
if kill -0 "$SETTING_PID" 2>/dev/null; then echo AVH19_SETTING_ALIVE; else wait "$SETTING_PID"; echo AVH19_SETTING_EXIT_$?; fi
'''

SMARTPHONE_START = b'''LD_LIBRARY_PATH=/system/lib /system/bin/SMARTPHONEPlayer >/tmp/avh19-sp.log 2>&1 &
SP_PID=$!
/bin/busybox sleep 2
if kill -0 "$SP_PID" 2>/dev/null; then echo AVH19_SP_ALIVE; else wait "$SP_PID"; echo AVH19_SP_EXIT_$?; fi
'''


def pad(data):
    return data + b"\0" * (-len(data) % 4)


def cpio_row(name, data, mode, inode):
    fields = (inode, mode, 0, 0, 1, 0, len(data), 0, 0, 0, 0,
              len(name) + 1, 0)
    header = b"070701" + b"".join(f"{n:08x}".encode() for n in fields)
    return pad(header + name.encode() + b"\0") + pad(data)


def find_module(tree, name):
    matches = list(tree.rglob(name + ".ko"))
    if len(matches) != 1:
        raise ValueError(f"expected one {name}.ko under {tree}; found {len(matches)}")
    return matches[0]


def build(busybox, modules, binder_legacy, output, smartphone=False,
          platform_deps=False):
    if output.exists():
        raise FileExistsError(f"refusing to replace {output}")
    bb = busybox.read_bytes()
    if bb[:6] != b"\x7fELF\x01\x01" or int.from_bytes(bb[18:20], "little") != 40:
        raise ValueError("BusyBox must be a 32-bit little-endian ARM ELF")
    phoff = struct.unpack_from("<I", bb, 28)[0]
    phsize, phcount = struct.unpack_from("<HH", bb, 42)
    if phsize < 32 or phoff + phsize * phcount > len(bb):
        raise ValueError("invalid BusyBox program headers")
    if any(struct.unpack_from("<I", bb, phoff + i * phsize)[0] == 3
           for i in range(phcount)):
        raise ValueError("BusyBox must be statically linked (no PT_INTERP)")
    init = INIT
    if platform_deps and not smartphone:
        raise ValueError("--platform-deps requires --smartphone")
    if smartphone:
        marker = b'LD_LIBRARY_PATH=/system/lib /system/bin/DIOPlayer '
        if init.count(marker) != 1:
            raise ValueError("DIOPlayer start marker changed")
        init = init.replace(marker, (PLATFORM_DEPS_START if platform_deps else b"") +
                            SMARTPHONE_START + marker)
    entries = [
        ("dev", b"", stat.S_IFDIR | 0o755),
        ("proc", b"", stat.S_IFDIR | 0o755),
        ("sys", b"", stat.S_IFDIR | 0o755),
        ("tmp", b"", stat.S_IFDIR | 0o1777),
        ("system", b"", stat.S_IFDIR | 0o755),
        ("bin", b"", stat.S_IFDIR | 0o755),
        ("mods", b"", stat.S_IFDIR | 0o755),
        ("bin/busybox", bb, stat.S_IFREG | 0o755),
        ("init", init, stat.S_IFREG | 0o755),
    ]
    for name in MODULES:
        entries.append((f"mods/{name}.ko", find_module(modules, name).read_bytes(),
                        stat.S_IFREG | 0o644))
    entries.append(("mods/binder_linux.ko", binder_legacy.read_bytes(),
                    stat.S_IFREG | 0o644))
    raw = bytearray()
    for inode, (name, data, mode) in enumerate(entries, 100000):
        raw.extend(cpio_row(name, data, mode, inode))
    raw.extend(cpio_row("TRAILER!!!", b"", 0, 100000 + len(entries)))
    output.write_bytes(gzip.compress(raw, 1))
    return {"entries": len(entries), "bytes": output.stat().st_size,
            "smartphone_started": smartphone,
            "platform_deps_started": platform_deps,
            "sha256": hashlib.sha256(output.read_bytes()).hexdigest()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--busybox", required=True, type=Path)
    p.add_argument("--modules", required=True, type=Path)
    p.add_argument("--binder-legacy", required=True, type=Path,
                   help="ARM module with Binder IPC protocol 7 for the supplied kernel")
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--smartphone", action="store_true",
                   help="also start stock SMARTPHONEPlayer before DIOPlayer")
    p.add_argument("--platform-deps", action="store_true",
                   help="also attempt DataManager and SettingServer")
    args = p.parse_args()
    print(build(args.busybox, args.modules, args.binder_legacy, args.output,
                args.smartphone, args.platform_deps))


if __name__ == "__main__":
    main()
