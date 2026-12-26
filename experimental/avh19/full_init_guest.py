#!/usr/bin/env python3
"""Run an exact AVH18/19 or AVIC18/19/20 Android-init guest without vendor files in Git.

The stock init binary and platform filesystem come from the official
update. Guest-only scripts pre-mount disposable partitions and trigger
stock source properties. --disable-media is a guest audio-path diagnostic.
"""

import argparse
import gzip
import hashlib
import json
import os
import plistlib
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


PROFILES = {
    "avic19-z920-z720-1.07": {
        "ramdisk_sha256": "d70364fc2049a9ee80234419e3e0215f984fef59b71950b198cbd9275ed0f620",
        "stock_init_sha256": "3da07b8129c2ed10b6d75fbe4d4d55d425de163a50bda3f0f5bda3d5a1688385",
        "platform_sha256": "eac9a48710f14aaa9601b30f76105aa33b85c9e1cdb40bdc40133efc30c5c490",
    },
    "avic18-z910-z710-1.06": {
        "ramdisk_sha256": "8aace323817adfa26ee99dd83bc9ab723eb64bc07ac34305f1f71d030d8828bf",
        "stock_init_sha256": "3da07b8129c2ed10b6d75fbe4d4d55d425de163a50bda3f0f5bda3d5a1688385",
        "platform_sha256": "81350331f73b5cc17f5c8bff3cd337e52e49949150932c0159eca5b52b2113fb",
    },
    "avh18-z9150-1.08": {
        "ramdisk_sha256": "646d4a7b84935600ab3d3c57a6701294a6e8877b82d5ab0b72a61c4ae5400ac0",
        "stock_init_sha256": "d908c94231137bf278d63220099c9a4894d496f3f2d7ea2d2d40d574d320ab84",
        "platform_sha256": "d181865325de186933cacfae90baf5e4303ffdd8bc3c2e36b8e9e49c4fa5334d",
    },
    "avh19-z9200-1.07": {
        "ramdisk_sha256": "2d272c692f986afa788a33ab77b6c6beb1649c32989ebc1d6d0db7bec5d6e356",
        "stock_init_sha256": "d908c94231137bf278d63220099c9a4894d496f3f2d7ea2d2d40d574d320ab84",
        "platform_sha256": "c5dbb13c86f977584bde91d2ab8cf7387d99f5ea30d42200feb473e876658eac",
    },
    "avic20-z930-1.06": {
        "ramdisk_sha256": "80d1b99934482ce8186442b683b8fb36c5d5a08000c3cd6eaac1e15ce679bab0",
        "stock_init_sha256": "3da07b8129c2ed10b6d75fbe4d4d55d425de163a50bda3f0f5bda3d5a1688385",
        "platform_sha256": "491f0c1a81002ab047121f8bfe24c2972c731cd603eaacf4ca5c8bc09130b7c7",
    },
}
PROFILES["avic20-eu-zx30-1.06"] = dict(PROFILES["avic20-z930-1.06"])
PROFILES["avh19-z9250-1.07"] = dict(PROFILES["avh19-z9200-1.07"])
PROFILES["avh18-eu-z9100-1.08"] = dict(PROFILES["avh18-z9150-1.08"])
GUEST_LIFECYCLE_PROFILES = frozenset((
    "avh18-z9150-1.08", "avh18-eu-z9100-1.08", "avic18-z910-z710-1.06",
    "avh19-z9200-1.07", "avh19-z9250-1.07",
    "avic19-z920-z720-1.07", "avic20-z930-1.06", "avic20-eu-zx30-1.06",
))
GUEST_DEBUG_PROFILES = frozenset((
    "avh18-z9150-1.08", "avic18-z910-z710-1.06",
    "avh19-z9200-1.07", "avic19-z920-z720-1.07",
    "avic20-z930-1.06",
))
MODULES = ("virtio_mmio", "virtio_blk", "crc16", "crc32c_generic",
           "libcrc32c", "mbcache", "jbd2", "ext4", "e1000")

WRAPPER = """#!/bin/busybox sh
if [ -e /.avh19-bootstrapped ]; then exec /init.stock "$@"; fi
/bin/busybox touch /.avh19-bootstrapped
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
exec >/dev/ttyAMA0 2>&1
echo AVH19_FULL_INIT_WRAPPER
for module in virtio_mmio virtio_blk crc16 crc32c_generic libcrc32c mbcache jbd2 ext4 e1000; do /bin/busybox insmod /mods/$module.ko; done
/bin/busybox mdev -s
/bin/busybox insmod /mods/binder_linux.ko devices=binder
/bin/busybox mkdir -p /system /data /extdata /cache
/bin/busybox mount -t ext4 -o ro /dev/vdd /system
/bin/busybox mount -t ext4 /dev/vdc /data
/bin/busybox mount -t ext4 /dev/vdb /extdata
/bin/busybox mount -t ext4 /dev/vda /cache
/bin/busybox grep -E ' /system | /data | /extdata | /cache ' /proc/mounts
echo AVH19_FULL_MOUNTS_DONE
exec /init.stock "$@"
"""

PROBE = """#!/bin/busybox sh
/bin/busybox sleep 8
echo AVH19_FULL_TRIGGER
LD_LIBRARY_PATH=/system/lib /system/bin/setprop sys.pioneer.initfinished 1
LD_LIBRARY_PATH=/system/lib /system/bin/setprop sys.pioneer.source.smp 1
LD_LIBRARY_PATH=/system/lib /system/bin/setprop sys.pioneer.source.dio 1
/bin/busybox sleep 5
echo AVH19_FULL_PROPERTIES
LD_LIBRARY_PATH=/system/lib /system/bin/getprop sys.pioneer.initfinished
LD_LIBRARY_PATH=/system/lib /system/bin/getprop sys.pioneer.source.smp
LD_LIBRARY_PATH=/system/lib /system/bin/getprop sys.pioneer.source.dio
LD_LIBRARY_PATH=/system/lib /system/bin/start dio_service
/bin/busybox sleep 15
echo AVH19_FULL_MONITOR
/bin/busybox ps
echo AVH19_FULL_SERVICES
LD_LIBRARY_PATH=/system/lib /bin/busybox timeout 3 /system/bin/service check DIOPlayer 2>&1
LD_LIBRARY_PATH=/system/lib /bin/busybox timeout 3 /system/bin/service check SMP_DeviceService 2>&1
LD_LIBRARY_PATH=/system/lib /bin/busybox timeout 3 /system/bin/service check IOSMgr 2>&1
echo AVH19_FULL_LISTENERS
/bin/busybox netstat -lnt
echo AVH19_FULL_END
/bin/busybox poweroff -f
"""


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_executable(path: Path, text: str) -> None:
    path.write_text(text)
    path.chmod(0o755)


def find_module(tree: Path, name: str) -> Path:
    matches = list(tree.rglob(name + ".ko"))
    if len(matches) != 1:
        raise ValueError(f"expected one {name}.ko under {tree}; found {len(matches)}")
    return matches[0]


def build_ramdisk(stock_ramdisk: Path, busybox: Path, modules: Path,
                  binder: Path, output: Path, disable_media: bool,
                  profile_name: str = "avh19-z9200-1.07",
                  guest_ios_status_shim: Path | None = None,
                  guest_dio_trace_shim: Path | None = None,
                  wait_audio_policy: bool = False,
                  guest_root_media: bool = False,
                  guest_rtsp_options: bool = False,
                  guest_aes_boundary_probe: Path | None = None,
                  guest_auth_setup_client: Path | None = None,
                  guest_setup_plist: Path | None = None,
                  guest_gdbserver: Path | None = None,
                  guest_gdb_lib_dir: Path | None = None) -> str:
    profile = PROFILES[profile_name]
    if wait_audio_policy and disable_media:
        raise ValueError("audio-policy wait requires the guest media service")
    if guest_root_media and (disable_media or not wait_audio_policy):
        raise ValueError("guest root media requires audio-policy wait without --disable-media")
    if guest_rtsp_options and not (guest_ios_status_shim and guest_dio_trace_shim and
                                   guest_root_media):
        raise ValueError("guest RTSP probe requires the measured guest listener inputs")
    if guest_auth_setup_client and not (guest_ios_status_shim and
                                        guest_dio_trace_shim and guest_root_media):
        raise ValueError("guest auth-setup control requires the measured listener inputs")
    if guest_setup_plist and not guest_auth_setup_client:
        raise ValueError("guest SETUP plist requires the guest auth/setup client")
    if bool(guest_gdbserver) != bool(guest_gdb_lib_dir):
        raise ValueError("guest gdbserver and its ARM glibc directory are required together")
    if guest_gdbserver and (not guest_setup_plist or profile_name not in GUEST_DEBUG_PROFILES):
        raise ValueError("guest debugger requires one of the exact tested SETUP profiles")
    if guest_aes_boundary_probe:
        if profile_name not in ("avh19-z9200-1.07", "avh19-z9250-1.07"):
            raise ValueError("AES boundary probe is pinned to the exact tested AVH19 image")
        if (guest_ios_status_shim or guest_dio_trace_shim or wait_audio_policy or
                guest_root_media or guest_rtsp_options or guest_auth_setup_client or
                guest_setup_plist):
            raise ValueError("AES boundary probe must run without lifecycle shims")
    if ((guest_ios_status_shim or guest_dio_trace_shim or guest_root_media) and
            profile_name not in GUEST_LIFECYCLE_PROFILES):
        raise ValueError("guest lifecycle probes are pinned to exact matched binaries")
    if sha256(stock_ramdisk) != profile["ramdisk_sha256"]:
        raise ValueError("stock ramdisk hash differs from the selected profile")
    with tempfile.TemporaryDirectory(prefix="avh19-init-") as directory:
        root = Path(directory)
        archive = gzip.decompress(stock_ramdisk.read_bytes())
        subprocess.run(["cpio", "-id", "--quiet", "--no-absolute-filenames"],
                       input=archive, cwd=root, check=True, capture_output=True)
        original_init = root / "init"
        if sha256(original_init) != profile["stock_init_sha256"]:
            raise ValueError("stock Android init hash differs from the tested image")
        original_init.rename(root / "init.stock")
        write_executable(root / "init", WRAPPER)

        for name in ("ueventd", "watchdogd"):
            link = root / "sbin" / name
            if not link.is_symlink() or link.readlink() != Path("../init"):
                raise ValueError(f"unexpected stock {name} link")
            link.unlink()
            link.symlink_to("../init.stock")

        (root / "bin").mkdir(exist_ok=True)
        shutil.copy2(busybox, root / "bin" / "busybox")
        (root / "mods").mkdir(exist_ok=True)
        for name in MODULES:
            shutil.copy2(find_module(modules, name), root / "mods" / (name + ".ko"))
        shutil.copy2(binder, root / "mods" / "binder_linux.ko")

        fstab = root / "fstab.freescale"
        lines = fstab.read_text().splitlines()
        entries = [line for line in lines if line.startswith("/dev/block/mmcblk0p")]
        if len(entries) != 4:
            raise ValueError("stock fstab layout changed")
        fstab.write_text("\n".join("# guest pre-mounted " + line if line in entries else line
                                   for line in lines) + "\n")

        rc = root / "init.jupiter.rc"
        rc.write_text(rc.read_text() + "\nservice avh19_probe /bin/busybox sh /avh19_probe.sh\n"
                      "    class main\n    console\n    user root\n    group root\n    oneshot\n")
        probe = PROBE
        if guest_ios_status_shim:
            guest = root / "guest"
            guest.mkdir(exist_ok=True)
            shutil.copy2(guest_ios_status_shim, guest / "guest-ios-status-shim.so")
            source = rc.read_text()
            marker = "service smp_service /system/bin/SMARTPHONEPlayer\n    class main\n"
            if source.count(marker) != 1:
                raise ValueError("stock SMARTPHONEPlayer service layout changed")
            rc.write_text(source.replace(marker, marker +
                                         "    setenv LD_PRELOAD /guest/guest-ios-status-shim.so\n"))
            marker = "echo AVH19_FULL_MONITOR\n"
            if probe.count(marker) != 1:
                raise ValueError("guest probe layout changed")
            probe = probe.replace(marker, "echo GUEST_IOS_SHIM_MARKER\n"
                                  "/bin/busybox cat /data/iap2-gate.log 2>&1\n" + marker)
        if guest_dio_trace_shim:
            guest = root / "guest"
            guest.mkdir(exist_ok=True)
            shutil.copy2(guest_dio_trace_shim, guest / "guest-dio-instantiate-trace.so")
            source = rc.read_text()
            marker = "service dio_service  /system/bin/DIOPlayer\n    class main\n"
            if source.count(marker) != 1:
                raise ValueError("stock DIOPlayer service layout changed")
            rc.write_text(source.replace(marker, marker +
                                         "    setenv LD_PRELOAD /guest/guest-dio-instantiate-trace.so\n"))
            marker = "echo AVH19_FULL_MONITOR\n"
            if probe.count(marker) != 1:
                raise ValueError("guest probe layout changed")
            probe = probe.replace(marker, "echo GUEST_DIO_INSTANTIATE_MARKER\n"
                                  "/bin/busybox cat /data/dio-instantiate.log 2>&1\n"
                                  "echo GUEST_AUDIO_MUTE_MARKER\n"
                                  "/bin/busybox cat /data/audio-mute-stub.log 2>&1\n"
                                  "echo GUEST_SETTING_GET_MARKER\n"
                                  "/bin/busybox cat /data/guest-setting-get.log 2>&1\n"
                                  "echo GUEST_BT_SEED_MARKER\n"
                                  "/bin/busybox cat /data/guest-bt-seed.log 2>&1\n" + marker)
            marker = "echo AVH19_FULL_END\n"
            if probe.count(marker) != 1:
                raise ValueError("guest final probe layout changed")
            sockets = ("echo GUEST_PORT7000_PROC\n"
                       "/bin/busybox cat /proc/net/tcp /proc/net/tcp6 | /bin/busybox grep ':1B58'\n"
                       "echo GUEST_DIO_FDS\n"
                       "for pid in $(/bin/busybox pidof DIOPlayer); do\n"
                       "  for fd in /proc/$pid/fd/*; do\n"
                       "    link=$(/bin/busybox readlink \"$fd\" 2>/dev/null)\n"
                       "    case \"$link\" in socket:*) echo \"$pid $fd $link\" ;; esac\n"
                       "  done\n"
                       "done\n")
            probe = probe.replace(marker, sockets + marker)
        if guest_aes_boundary_probe:
            guest = root / "guest"
            guest.mkdir(exist_ok=True)
            shutil.copy2(guest_aes_boundary_probe, guest / "guest-aes-boundary-probe.so")
            source = rc.read_text()
            marker = "service dio_service  /system/bin/DIOPlayer\n    class main\n"
            if source.count(marker) != 1:
                raise ValueError("stock DIOPlayer service layout changed")
            rc.write_text(source.replace(marker, marker +
                                         "    setenv LD_PRELOAD /guest/guest-aes-boundary-probe.so\n"))
            marker = "echo AVH19_FULL_MONITOR\n"
            if probe.count(marker) != 1:
                raise ValueError("guest AES probe layout changed")
            probe = probe.replace(marker, "echo GUEST_AES_BOUNDARY_MARKER\n"
                                  "/bin/busybox cat /data/aes-boundary.log 2>&1\n"
                                  + marker)
        if wait_audio_policy:
            marker = "LD_LIBRARY_PATH=/system/lib /system/bin/setprop sys.pioneer.source.dio 1\n"
            if probe.count(marker) != 1:
                raise ValueError("guest DIO source trigger layout changed")
            retry = ("  if [ \"$attempt\" = 1 ]; then\n"
                     "    echo GUEST_ROOT_MEDIA_START\n"
                     "    LD_LIBRARY_PATH=/system/lib /system/bin/mediaserver >/dev/console 2>&1 &\n"
                     "  fi\n" if guest_root_media else
                     "  LD_LIBRARY_PATH=/system/lib /system/bin/start media\n")
            gate = ("echo GUEST_AUDIO_POLICY_WAIT\n"
                    "for attempt in 1 2 3 4 5 6 7 8; do\n"
                    "  policy=$(LD_LIBRARY_PATH=/system/lib /system/bin/service check media.audio_policy 2>&1)\n"
                    "  echo \"policy-$attempt $policy\"\n"
                    "  case \"$policy\" in \"Service media.audio_policy: found\"*) break ;; esac\n"
                    + retry +
                    "  /bin/busybox sleep 1\n"
                    "done\n" + marker)
            probe = probe.replace(marker, gate)
            marker = "echo AVH19_FULL_LISTENERS\n"
            if probe.count(marker) != 1:
                raise ValueError("guest listener probe layout changed")
            probe = probe.replace(marker, "echo GUEST_AUDIO_POLICY_FINAL\n"
                                  "LD_LIBRARY_PATH=/system/lib /system/bin/service check media.audio_policy 2>&1\n"
                                  + marker)
        if guest_rtsp_options:
            marker = "echo AVH19_FULL_END\n"
            if probe.count(marker) != 1:
                raise ValueError("guest RTSP probe layout changed")
            request = ("echo GUEST_RTSP_OPTIONS_BEGIN\n"
                       "(/bin/busybox printf 'OPTIONS rtsp://127.0.0.1:7000/ RTSP/1.0\\r\\nCSeq: 1\\r\\nUser-Agent: Pwnoneer-Guest-Probe\\r\\n\\r\\n'; /bin/busybox sleep 2) | "
                       "/bin/busybox timeout 4 /bin/busybox telnet 127.0.0.1 7000 2>&1\n"
                       "echo GUEST_RTSP_OPTIONS_END\n")
            probe = probe.replace(marker, request + marker)
        if guest_auth_setup_client:
            guest = root / "guest"
            guest.mkdir(exist_ok=True)
            elf = guest_auth_setup_client.read_bytes()
            if elf[:5] != b"\x7fELF\x01" or int.from_bytes(elf[18:20], "little") != 40:
                raise ValueError("guest auth-setup client must be a 32-bit ARM ELF")
            shutil.copy2(guest_auth_setup_client, guest / "guest-rtsp-auth-client")
            if guest_setup_plist:
                payload = guest_setup_plist.read_bytes()
                decoded = plistlib.loads(payload)
                if (set(decoded) != {"name", "et", "ekey", "eiv"} or
                        decoded["name"] != "PwnoneerGuest" or decoded["et"] != 16 or
                        decoded["eiv"] != bytes(16) or
                        decoded["ekey"] not in (bytes([0x5a]) * 16,
                                                bytes([0x5a]) * 17,
                                                bytes([0x5a]) * 160)):
                    raise ValueError("guest SETUP plist does not match bounded control")
                if len(decoded["ekey"]) == 160 and not guest_gdbserver:
                    raise ValueError("160-byte guest canary check requires GDB attachment")
                shutil.copy2(guest_setup_plist, guest / "guest-setup.bplist")
            marker = "echo AVH19_FULL_END\n"
            if probe.count(marker) != 1:
                raise ValueError("guest auth-setup probe layout changed")
            client_argument = " /guest/guest-setup.bplist" if guest_setup_plist else ""
            debug_attach = ""
            if guest_gdbserver:
                shutil.copy2(guest_gdbserver, root / "bin" / "gdbserver")
                (root / "lib").mkdir(exist_ok=True)
                for name in ("ld-linux.so.3", "libc.so.6", "libdl.so.2",
                             "libgcc_s.so.1"):
                    shutil.copy2(guest_gdb_lib_dir / name, root / "lib" / name)
                debug_attach = ("echo GUEST_GDB_ATTACH\n"
                                "pid=$(/bin/busybox pidof DIOPlayer)\n"
                                "echo GUEST_GDB_PID \"$pid\"\n"
                                "/bin/gdbserver --attach /dev/ttyAMA1 \"$pid\" >/dev/console 2>&1 &\n"
                                "/bin/busybox sleep 20\n")
            request = (debug_attach +
                       "/bin/busybox rm -f /data/mfi-open-trace.log\n"
                       "/bin/busybox rm -f /data/mfi-model.log\n"
                       "echo GUEST_DIO_PRE_SETUP_PID\n"
                       "/bin/busybox pidof DIOPlayer\n"
                       "echo GUEST_RTSP_AUTH_SETUP_BEGIN\n"
                       "/bin/busybox timeout 5 /guest/guest-rtsp-auth-client" +
                       client_argument + " 2>&1\n"
                       "echo GUEST_RTSP_AUTH_SETUP_END\n"
                       "echo GUEST_DIO_POST_SETUP_PID\n"
                       "/bin/busybox pidof DIOPlayer\n"
                       "echo GUEST_SETUP_DMESG\n"
                       "/bin/busybox dmesg | /bin/busybox tail -n 18\n"
                       "echo GUEST_SETUP_DMESG_END\n"
                       "echo GUEST_MFI_OPEN_TRACE\n"
                       "/bin/busybox cat /data/mfi-open-trace.log 2>&1\n"
                       "echo GUEST_MFI_OPEN_TRACE_END\n"
                       "echo GUEST_MFI_MODEL_TRACE\n"
                       "/bin/busybox cat /data/mfi-model.log 2>&1\n"
                       "echo GUEST_MFI_MODEL_TRACE_END\n"
                       "echo GUEST_MFI_I2C_CHECK\n"
                       "/bin/busybox ls -l /dev/i2c-1 2>&1\n"
                       "echo GUEST_MFI_I2C_CHECK_END\n")
            probe = probe.replace(marker, request + marker)
        write_executable(root / "avh19_probe.sh", probe)
        if disable_media or guest_root_media:
            rc = root / "init.rc"
            source = rc.read_text()
            marker = "service media /system/bin/mediaserver\n    class main\n"
            if source.count(marker) != 1 or source.count("    onrestart restart media\n") != 2:
                raise ValueError("stock media service layout changed")
            source = source.replace(marker, marker + "    disabled\n")
            comment = ("    # guest: no automatic media restart\n" if guest_root_media
                       else "    # guest: media disabled for audio HAL isolation\n")
            source = source.replace("    onrestart restart media\n", comment)
            rc.write_text(source)

        entries = [Path("."), *sorted((path.relative_to(root) for path in root.rglob("*")),
                                     key=lambda path: (len(path.parts), str(path)))]
        for entry in reversed(entries):
            os.utime(root / entry, (0, 0), follow_symlinks=False)
        names = b"\0".join(str(entry).encode() for entry in entries) + b"\0"
        # Normalize host extraction ownership. This is the metadata used by
        # the measured guest runs; the stock init executable bytes are pinned.
        packed = subprocess.run(["cpio", "--null", "-o", "-H", "newc",
                                 "--reproducible", "--owner=1000:1000"],
                                cwd=root, input=names, capture_output=True, check=True)
        output.write_bytes(gzip.compress(packed.stdout, 1))
    return sha256(output)


def create_guest_ext4(path: Path) -> None:
    with path.open("wb") as stream:
        stream.truncate(64 * 1024 * 1024)
    subprocess.run(["mkfs.ext4", "-F", "-q", str(path)], check=True)


def tombstone_processes(data_image: Path) -> list[str]:
    listed = subprocess.run(["debugfs", "-R", "ls -l /tombstones", str(data_image)],
                            capture_output=True, text=True, check=True).stdout
    names = []
    for number in re.findall(r"tombstone_(\d+)", listed):
        content = subprocess.run(
            ["debugfs", "-R", f"cat /tombstones/tombstone_{number}", str(data_image)],
            capture_output=True, text=True, check=True).stdout
        match = re.search(r">>> ([^<]+) <<<", content)
        if match:
            names.append(match.group(1).strip())
    return names


def run(kernel: Path, initrd: Path, platform: Path, log: Path,
        result: Path, disable_media: bool,
        profile_name: str = "avh19-z9200-1.07",
        synthetic_iap2_status: bool = False,
        dio_instantiate_trace: bool = False,
        wait_audio_policy: bool = False,
        guest_root_media: bool = False,
        guest_rtsp_options: bool = False,
        guest_aes_boundary_probe: bool = False,
        guest_auth_setup_client: bool = False,
        guest_setup_plist: Path | None = None,
        guest_gdb_socket: Path | None = None) -> dict:
    profile = PROFILES[profile_name]
    if sha256(platform) != profile["platform_sha256"]:
        raise ValueError("platform image hash differs from the selected profile")
    with tempfile.TemporaryDirectory(prefix="avh19-volumes-") as directory:
        root = Path(directory)
        volumes = {name: root / (name + ".img") for name in ("data", "extdata", "cache")}
        for path in volumes.values():
            create_guest_ext4(path)
        command = ["qemu-system-arm", "-M", "virt,highmem=off", "-cpu", "cortex-a15",
                   "-m", "768M", "-kernel", str(kernel), "-initrd", str(initrd),
                   "-append", "console=ttyAMA0 rdinit=/init androidboot.hardware=freescale"]
        # QEMU virtio MMIO enumeration reverses the attachment order here.
        for index, path in enumerate((platform, volumes["data"], volumes["extdata"],
                                      volumes["cache"])):
            command += ["-drive", f"file={path},format=raw,if=none,id=d{index}"
                        + (",readonly=on" if index == 0 else ""),
                        "-device", f"virtio-blk-device,drive=d{index}"]
        command += ["-netdev", "user,id=n0,restrict=on", "-device", "e1000,netdev=n0",
                    "-display", "none", "-monitor", "none", "-serial", "stdio",
                    "-serial", (f"unix:{guest_gdb_socket},server=on,wait=off"
                                if guest_gdb_socket else "null"), "-no-reboot"]
        if guest_gdb_socket:
            if guest_gdb_socket.exists():
                raise FileExistsError(f"refusing to replace guest GDB socket {guest_gdb_socket}")
            with log.open("wb") as stream:
                process = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT)
                try:
                    exit_code = process.wait(timeout=120)
                    timed_out = False
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
                    exit_code, timed_out = None, True
            output = log.read_bytes()
        else:
            try:
                process = subprocess.run(command, capture_output=True, timeout=45)
                output = process.stdout + process.stderr
                exit_code, timed_out = process.returncode, False
            except subprocess.TimeoutExpired as error:
                output = (error.stdout or b"") + (error.stderr or b"")
                exit_code, timed_out = None, True
            log.write_bytes(output)
        text = output.decode("utf-8", "replace")
        process_section = (text.split("AVH19_FULL_MONITOR", 1)[1].split("AVH19_FULL_SERVICES", 1)[0]
                           if "AVH19_FULL_MONITOR" in text and "AVH19_FULL_SERVICES" in text else "")
        service_section = (text.split("AVH19_FULL_SERVICES", 1)[1].split("AVH19_FULL_LISTENERS", 1)[0]
                           if "AVH19_FULL_SERVICES" in text and "AVH19_FULL_LISTENERS" in text else "")
        listener_section = (text.split("AVH19_FULL_LISTENERS", 1)[1].split("AVH19_FULL_END", 1)[0]
                            if "AVH19_FULL_LISTENERS" in text and "AVH19_FULL_END" in text else "")
        names = tombstone_processes(volumes["data"])
        report = {
            "profile": profile_name,
            "stock_ramdisk_sha256": profile["ramdisk_sha256"],
            "kernel_sha256": sha256(kernel), "initrd_sha256": sha256(initrd),
            "platform_sha256": sha256(platform), "media_disabled_in_guest": disable_media,
            "qemu_exit": exit_code, "timed_out": timed_out,
            "platform_mounted_readonly": "/dev/vdd /system ext4 ro" in text,
            "stock_init_reached_monitor": "AVH19_FULL_MONITOR" in text,
            "data_manager_alive": "/system/bin/DataManager" in process_section,
            "setting_server_alive": "/system/bin/SettingServer" in process_section,
            "mediaserver_alive": "/system/bin/mediaserver" in process_section,
            "smartphone_player_alive": "/system/bin/SMARTPHONEPlayer" in process_section,
            "dio_player_alive": "/system/bin/DIOPlayer" in process_section,
            "dio_binder_registered": "Service DIOPlayer: found" in service_section,
            "smp_binder_registered": "Service SMP_DeviceService: found" in service_section,
            "iosmgr_binder_registered": "Service IOSMgr: found" in service_section,
            "rtsp_listener_observed": ":7000 " in listener_section,
            "tombstone_processes": names,
            "guest_end": "AVH19_FULL_END" in text,
            "guest_debug_trace_enabled": bool(guest_gdb_socket),
        }
        if synthetic_iap2_status:
            normalized = text.replace("\r\n", "\n").replace("\r", "\n")
            marker = "GUEST_IOS_SHIM_MARKER\n"
            section = (normalized.split(marker, 1)[1].split("AVH19_FULL_MONITOR", 1)[0]
                       if marker in normalized else "")
            report["synthetic_iap2_status"] = {
                "guest_only": True,
                "shim_loaded": "shim-loaded\n" in section,
                "manager_found": "manager-found\n" in section,
                "client_slot_present": "client-present\n" in section,
                "client_slot_missing": "client-missing\n" in section,
                "ready_bit_set_in_guest": "ready-bit-set\n" in section,
                "status_call_returned": "status-returned\n" in section,
                "status_transition_observed": ("status-not-1\n" in section and
                                               "status-now-1\n" in section),
                "callback_delivery_proved": False,
            }
        if dio_instantiate_trace:
            normalized = text.replace("\r\n", "\n").replace("\r", "\n")
            marker = "GUEST_DIO_INSTANTIATE_MARKER\n"
            section = (normalized.split(marker, 1)[1].split("AVH19_FULL_MONITOR", 1)[0]
                       if marker in normalized else "")
            report["dio_instantiate_trace"] = {
                "guest_only": True,
                "stock_call_entered": "instantiate-enter\n" in section,
                "stock_symbol_resolved": "instantiate-resolved\n" in section,
                "stock_call_returned": "instantiate-returned\n" in section,
                "audio_mute_stub_called": "mute-stub-called\n" in section,
                "smartphone_setup_stub_called": "setup-get-stub-called\n" in section,
                "synthetic_bt_address_seeded": "guest-bt-seeded\n" in section,
            }
            port_marker = "GUEST_PORT7000_PROC\n"
            fd_marker = "GUEST_DIO_FDS\n"
            ports = (normalized.split(port_marker, 1)[1].split(fd_marker, 1)[0]
                     if port_marker in normalized and fd_marker in normalized else "")
            fds = (normalized.split(fd_marker, 1)[1].split("AVH19_FULL_END", 1)[0]
                   if fd_marker in normalized else "")
            port_inodes = set()
            for line in ports.splitlines():
                fields = line.split()
                if len(fields) > 9 and fields[1].endswith(":1B58") and fields[3] == "0A":
                    port_inodes.add(fields[9])
            dio_inodes = set(re.findall(r"/proc/\d+/fd/\d+ socket:\[(\d+)\]", fds))
            report["rtsp_port7000_owned_by_dio"] = bool(port_inodes & dio_inodes)
        if wait_audio_policy:
            normalized = text.replace("\r\n", "\n").replace("\r", "\n")
            wait = (normalized.split("GUEST_AUDIO_POLICY_WAIT\n", 1)[1]
                    .split("AVH19_FULL_PROPERTIES", 1)[0]
                    if "GUEST_AUDIO_POLICY_WAIT\n" in normalized else "")
            final = (normalized.split("GUEST_AUDIO_POLICY_FINAL\n", 1)[1]
                     .split("AVH19_FULL_LISTENERS", 1)[0]
                     if "GUEST_AUDIO_POLICY_FINAL\n" in normalized else "")
            report["audio_policy_gate"] = {
                "guest_only": True,
                "ready_before_dio": bool(re.search(
                    r"policy-\d+ Service media\.audio_policy: found", wait)),
                "registered_at_snapshot": "Service media.audio_policy: found" in final,
                "guest_root_media_launched": "GUEST_ROOT_MEDIA_START\n" in wait,
            }
        if guest_root_media:
            report["stock_media_autostart_disabled_in_guest"] = True
        if guest_rtsp_options:
            normalized = text.replace("\r\n", "\n").replace("\r", "\n")
            begin, end = "GUEST_RTSP_OPTIONS_BEGIN\n", "GUEST_RTSP_OPTIONS_END\n"
            section = (normalized.split(begin, 1)[1].split(end, 1)[0]
                       if begin in normalized and end in normalized else "")
            status = re.search(r"RTSP/1\.0\s+(\d{3})[^\n]*", section)
            report["guest_rtsp_options"] = {
                "guest_only": True,
                "probe_completed": bool(section),
                "status_line": status.group(0) if status else None,
                "response_observed": bool(status),
                "cseq_1_echoed": bool(re.search(r"(?im)^CSeq:\s*1\s*$", section)),
            }
        if guest_aes_boundary_probe:
            normalized = text.replace("\r\n", "\n").replace("\r", "\n")
            marker = "GUEST_AES_BOUNDARY_MARKER\n"
            section = (normalized.split(marker, 1)[1].split("AVH19_FULL_MONITOR", 1)[0]
                       if marker in normalized else "")
            report["guest_aes_boundary"] = {
                "guest_only": True,
                "probe_loaded": "aes-probe-loaded\n" in section,
                "control_16_guard_intact": "aes-control-guard-intact\n" in section,
                "length_17_first_guard_byte_changed":
                    "aes-17-first-guard-changed\n" in section,
                "long_32_guard_changed": "aes-long-guard-changed\n" in section,
                "network_reachability_proved": False,
            }
        if guest_auth_setup_client:
            normalized = text.replace("\r\n", "\n").replace("\r", "\n")
            begin, end = "GUEST_RTSP_AUTH_SETUP_BEGIN\n", "GUEST_RTSP_AUTH_SETUP_END\n"
            section = (normalized.split(begin, 1)[1].split(end, 1)[0]
                       if begin in normalized and end in normalized else "")
            status = re.search(r"RTSP/1\.0\s+(\d{3})[^\n]*", section)
            auth_status = re.search(r"(?m)^AUTH_STATUS_(\d{3})$", section)
            setup_status = re.search(r"(?m)^SETUP_STATUS_(\d{3})$", section)
            setup_body = re.search(r"(?m)^SETUP_BODY_BYTES_(\d+)$", section)
            device_marker, device_end = "GUEST_MFI_I2C_CHECK\n", "GUEST_MFI_I2C_CHECK_END\n"
            device_section = (normalized.split(device_marker, 1)[1].split(device_end, 1)[0]
                              if device_marker in normalized and device_end in normalized
                              else "")
            trace_marker, trace_end = "GUEST_MFI_OPEN_TRACE\n", "GUEST_MFI_OPEN_TRACE_END\n"
            trace_section = (normalized.split(trace_marker, 1)[1].split(trace_end, 1)[0]
                             if trace_marker in normalized and trace_end in normalized
                             else "")
            model_marker, model_end = "GUEST_MFI_MODEL_TRACE\n", "GUEST_MFI_MODEL_TRACE_END\n"
            model_section = (normalized.split(model_marker, 1)[1].split(model_end, 1)[0]
                             if model_marker in normalized and model_end in normalized
                             else "")
            before_pid_section = (normalized.split("GUEST_DIO_PRE_SETUP_PID\n", 1)[1]
                                  .split("GUEST_RTSP_AUTH_SETUP_BEGIN\n", 1)[0]
                                  if "GUEST_DIO_PRE_SETUP_PID\n" in normalized else "")
            after_pid_section = (normalized.split("GUEST_DIO_POST_SETUP_PID\n", 1)[1]
                                 .split("GUEST_SETUP_DMESG\n", 1)[0]
                                 if "GUEST_DIO_POST_SETUP_PID\n" in normalized else "")
            before_pid = re.search(r"(?m)^(\d+)$", before_pid_section)
            after_pid = re.search(r"(?m)^(\d+)$", after_pid_section)
            report["guest_auth_setup_control"] = {
                "guest_only": True,
                "probe_completed": bool(section),
                "status_line": status.group(0) if status else None,
                "response_observed": bool(status or auth_status),
                "auth_status_code": (int(auth_status.group(1)) if auth_status else
                                     int(status.group(1)) if status else None),
                "setup_status_code": (int(setup_status.group(1)) if setup_status else None),
                "setup_body_bytes": (int(setup_body.group(1)) if setup_body else None),
                "setup_no_response": "SETUP_NO_RESPONSE\n" in section,
                "request_body_bytes": (33 if "AUTH_CLIENT_SENT_BODY_33\n" in section
                                       else None),
                "synthetic_client_key": True,
                "mfi_i2c_device_present": bool(re.search(r"(?m)^crw\S*.* /dev/i2c-1$",
                                                      device_section)),
                "mfi_i2c_open_failed_after_request":
                    "mfi-i2c-open-failed\n" in trace_section,
                "synthetic_mfi_i2c_used": "mfi-fake-open\n" in model_section,
                "synthetic_mfi_commands": re.findall(r"(?m)^mfi-command-([0-9a-f]{2})$",
                                                     model_section),
                "dio_pid_before_setup": (int(before_pid.group(1)) if before_pid else None),
                "dio_pid_after_setup": (int(after_pid.group(1)) if after_pid else None),
                "dio_pid_changed_after_setup": bool(before_pid and after_pid and
                                                    before_pid.group(1) != after_pid.group(1)),
            }
            if guest_setup_plist:
                report["guest_auth_setup_control"]["setup_plist_sha256"] = sha256(
                    guest_setup_plist)
                report["guest_auth_setup_control"]["setup_ekey_bytes"] = len(
                    plistlib.loads(guest_setup_plist.read_bytes())["ekey"])
        result.write_text(json.dumps(report, indent=2) + "\n")
        return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("ramdisk", "busybox", "modules", "binder", "kernel", "platform",
                 "initrd", "log", "result"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--disable-media", action="store_true")
    parser.add_argument("--guest-ios-status-shim", type=Path,
                        help="guest-only AVH19 iAP2 status diagnostic library")
    parser.add_argument("--guest-dio-trace-shim", type=Path,
                        help="guest-only AVH19 DIO instantiate call/return trace")
    parser.add_argument("--wait-audio-policy", action="store_true",
                        help="wait for guest media.audio_policy before starting DIO")
    parser.add_argument("--guest-root-media", action="store_true",
                        help="start stock mediaserver as guest root after disabling its auto-start")
    parser.add_argument("--guest-rtsp-options", action="store_true",
                        help="send one harmless RTSP OPTIONS to loopback inside the isolated guest")
    parser.add_argument("--guest-aes-boundary-probe", type=Path,
                        help="direct stock AirPlay AES boundary check in the isolated guest only")
    parser.add_argument("--guest-auth-setup-client", type=Path,
                        help="send one normal 33-byte auth-setup request inside the isolated guest")
    parser.add_argument("--guest-setup-plist", type=Path,
                        help="bounded 16/17-byte ekey SETUP plist for the same guest connection")
    parser.add_argument("--guest-gdbserver", type=Path,
                        help="guest-only ARM gdbserver for exact SETUP call tracing")
    parser.add_argument("--guest-gdb-lib-dir", type=Path,
                        help="matching ARM glibc runtime for guest gdbserver")
    parser.add_argument("--guest-gdb-socket", type=Path,
                        help="host Unix socket for the guest's second serial port")
    parser.add_argument("--profile", choices=sorted(PROFILES),
                        default="avh19-z9200-1.07")
    args = parser.parse_args()
    if bool(args.guest_gdbserver) != bool(args.guest_gdb_socket):
        raise ValueError("guest gdbserver and host serial socket are required together")
    digest = build_ramdisk(args.ramdisk, args.busybox, args.modules, args.binder,
                           args.initrd, args.disable_media, args.profile,
                           args.guest_ios_status_shim, args.guest_dio_trace_shim,
                           args.wait_audio_policy, args.guest_root_media,
                           args.guest_rtsp_options, args.guest_aes_boundary_probe,
                           args.guest_auth_setup_client, args.guest_setup_plist,
                           args.guest_gdbserver, args.guest_gdb_lib_dir)
    report = run(args.kernel, args.initrd, args.platform, args.log, args.result,
                 args.disable_media, args.profile, bool(args.guest_ios_status_shim),
                 bool(args.guest_dio_trace_shim), args.wait_audio_policy,
                 args.guest_root_media, args.guest_rtsp_options,
                 bool(args.guest_aes_boundary_probe), bool(args.guest_auth_setup_client),
                 args.guest_setup_plist, args.guest_gdb_socket)
    if report["initrd_sha256"] != digest:
        raise AssertionError("initrd changed after build")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
