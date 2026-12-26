#!/usr/bin/env python3
"""Run the pinned WS02 guest and one loopback-only CarPlay control."""

import argparse
import hashlib
import json
import os
import pty
import select
import subprocess
import sys
import time
import tty
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("options", "auth", "setup16", "uid0"))
    parser.add_argument("--kernel", type=Path, required=True)
    parser.add_argument("--initrd", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True,
                        help="JSON result path outside this repository")
    parser.add_argument("--qemu", default="qemu-system-arm")
    args = parser.parse_args()
    repository = Path(__file__).resolve().parents[2]
    if args.output.resolve().is_relative_to(repository):
        parser.error("guest logs must stay outside the repository")
    log_path = args.output.with_suffix(".serial.log")
    if args.output.exists() or log_path.exists():
        parser.error("refusing to replace existing result or serial log")
    master, slave = pty.openpty()
    tty.setraw(slave)
    command = [args.qemu, "-M", "virt,highmem=off", "-cpu", "cortex-a15",
               "-m", "768M", "-device", "qemu-xhci", "-device", "usb-tablet",
               "-netdev", "user,id=n0,restrict=on,hostfwd=tcp:127.0.0.1:27082-10.0.2.15:7000",
               "-device", "e1000,netdev=n0", "-kernel", str(args.kernel),
               "-initrd", str(args.initrd), "-append", "console=ttyAMA0 rdinit=/init",
               "-display", "none", "-monitor", "none", "-serial", "stdio",
               "-serial", "null", "-no-reboot"]
    process = subprocess.Popen(command, stdin=slave, stdout=slave, stderr=slave,
                               start_new_session=True)
    os.close(slave)
    serial = bytearray()
    result = {"stage": args.stage, "listener_ready": False,
              "guest_only": True, "host_forward": "127.0.0.1:27082"}
    deadline = time.monotonic() + 100
    try:
        while time.monotonic() < deadline:
            ready, _, _ = select.select([master], [], [], 0.2)
            if ready:
                try:
                    chunk = os.read(master, 65536)
                except OSError:
                    break
                if not chunk:
                    break
                serial.extend(chunk)
            if b"A5650_NO_LISTENER" in serial:
                break
            if b"A5650_RTSP_READY" not in serial:
                continue
            result["listener_ready"] = True
            client = subprocess.run([sys.executable,
                                     str(Path(__file__).with_name("guest_client.py")),
                                     args.stage], capture_output=True, text=True,
                                    timeout=15)
            result["client_rc"] = client.returncode
            result["client_stdout"] = client.stdout.strip()
            result["client_stderr"] = client.stderr.strip()[-500:]
            if args.stage == "uid0":
                until = time.monotonic() + 14
                while time.monotonic() < until and b"uid=0(root) gid=0(root)" not in serial:
                    ready, _, _ = select.select([master], [], [], 0.2)
                    if ready:
                        try:
                            serial.extend(os.read(master, 65536))
                        except OSError:
                            break
            break
    finally:
        process.terminate()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        os.close(master)
    result["uid0_marker"] = (b"A5650_MARKER_PRESENT" in serial and
                             b"uid=0(root) gid=0(root)" in serial)
    result["serial_log_sha256"] = hashlib.sha256(serial).hexdigest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_bytes(serial)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    expected = ("OPTIONS_STATUS 200" if args.stage == "options" else
                "AUTH_STATUS 200" if args.stage == "auth" else
                "SETUP_STATUS 200" if args.stage == "setup16" else
                "AUTH_STATUS 200")
    if (not result["listener_ready"] or result.get("client_rc") != 0 or
            expected not in result.get("client_stdout", "") or
            (args.stage == "uid0" and not result["uid0_marker"])):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
