#!/usr/bin/env python3
"""Run the official AVH19 platform in a bounded, network-restricted ARM guest."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def run(kernel, initrd, platform, log, result):
    cmd = [
        "qemu-system-arm", "-M", "virt,highmem=off", "-cpu", "cortex-a15",
        "-m", "768M", "-kernel", str(kernel), "-initrd", str(initrd),
        "-append", "console=ttyAMA0 rdinit=/init",
        "-drive", f"file={platform},format=raw,if=none,id=d0,readonly=on",
        "-device", "virtio-blk-device,drive=d0",
        "-netdev", "user,id=n0,restrict=on", "-device", "e1000,netdev=n0",
        "-display", "none", "-monitor", "none", "-serial", "stdio",
        "-serial", "null", "-no-reboot",
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=60)
        output = proc.stdout + proc.stderr
        exit_code = proc.returncode
        timed_out = False
    except subprocess.TimeoutExpired as exc:
        output = (exc.stdout or b"") + (exc.stderr or b"")
        exit_code = None
        timed_out = True
    log.write_bytes(output)
    data = output.decode("utf-8", "replace")
    process_section = (data.split("AVH19_DIO_PROC", 1)[1].split("AVH19_LISTENERS", 1)[0]
                       if "AVH19_DIO_PROC" in data and "AVH19_LISTENERS" in data else "")
    smartphone_section = (data.split("AVH19_SP_PROC", 1)[1].split("AVH19_BINDER_SERVICES", 1)[0]
                          if "AVH19_SP_PROC" in data and "AVH19_BINDER_SERVICES" in data else "")
    service_section = (data.split("AVH19_BINDER_SERVICES", 1)[1].split("AVH19_LISTENERS", 1)[0]
                       if "AVH19_BINDER_SERVICES" in data and "AVH19_LISTENERS" in data else "")
    listeners_section = (data.split("AVH19_LISTENERS", 1)[1].split("AVH19_GUEST_END", 1)[0]
                         if "AVH19_LISTENERS" in data and "AVH19_GUEST_END" in data else "")
    report = {
        "kernel_sha256": sha(kernel), "initrd_sha256": sha(initrd),
        "platform_sha256": sha(platform), "qemu_exit": exit_code,
        "timed_out": timed_out,
        "system_mounted": "AVH19_SYSTEM_MOUNTED" in data,
        "service_manager_alive": "AVH19_SM_ALIVE" in data,
        "connectmanager_alive": "AVH19_CM_ALIVE" in data,
        "smartphone_started": "AVH19_SP_ALIVE" in data or "AVH19_SP_EXIT_" in data,
        "smartphone_alive": "AVH19_SP_ALIVE" in data,
        "setting_server_alive": "AVH19_SETTING_ALIVE" in data,
        "data_manager_alive": "AVH19_DATA_ALIVE" in data,
        "platform_tmpfs_ready": "AVH19_TMPFS_READY" in data,
        "smartphone_maps_iosmgr": "/system/lib/libiosmgr.so" in smartphone_section,
        "smartphone_service_listed": "Service SMP_DeviceService: found" in service_section,
        "dio_service_listed": "Service DIOPlayer: found" in service_section,
        "dio_alive": "AVH19_DIO_ALIVE" in data,
        "dio_state_sleeping": "State:\tS (sleeping)" in process_section,
        "dio_maps_airplay": "/system/lib/libairplay.so" in process_section,
        "dio_maps_dioserver": "/system/lib/libdioserver.so" in process_section,
        "rtsp_listener_observed": ":7000 " in listeners_section,
        "guest_end": "AVH19_GUEST_END" in data,
    }
    result.write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kernel", required=True, type=Path)
    p.add_argument("--initrd", required=True, type=Path)
    p.add_argument("--platform", required=True, type=Path)
    p.add_argument("--log", required=True, type=Path)
    p.add_argument("--result", required=True, type=Path)
    a = p.parse_args()
    print(json.dumps(run(a.kernel, a.initrd, a.platform, a.log, a.result), indent=2))


if __name__ == "__main__":
    main()
