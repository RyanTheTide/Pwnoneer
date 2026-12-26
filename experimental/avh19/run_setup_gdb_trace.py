#!/usr/bin/env python3
"""Start a guest runner and attach GDB when its DIO process is ready."""

import argparse
import json
import subprocess
import time
from pathlib import Path


def run(guest_log: Path, gdb_script: Path, gdb_log: Path,
        runner_log: Path, command: list[str]) -> dict:
    if not command or command[0] == "--":
        command = command[1:]
    if not command:
        raise ValueError("missing guest runner command after --")
    for path in (guest_log, gdb_log, runner_log):
        if path.exists():
            raise FileExistsError(f"refusing to replace {path}")
    with runner_log.open("wb") as output:
        guest = subprocess.Popen(command, stdout=output, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 85
        while time.monotonic() < deadline:
            if guest_log.exists() and "Remote debugging using /dev/ttyAMA1" in guest_log.read_text(
                    errors="replace"):
                break
            if guest.poll() is not None:
                raise RuntimeError("guest finished before debugger attachment")
            time.sleep(0.1)
        else:
            guest.terminate()
            guest.wait(timeout=5)
            raise TimeoutError("guest did not reach GDB attachment marker")
        with gdb_log.open("wb") as debugger_output:
            debugger = subprocess.run(["gdb", "-q", "-batch", "-x", str(gdb_script)],
                                      stdout=debugger_output,
                                      stderr=subprocess.STDOUT, timeout=55)
        guest_return = guest.wait(timeout=90)
    debugger_text = gdb_log.read_text(errors="replace")
    result = {
        "guest_return": guest_return,
        "gdb_return": debugger.returncode,
        "before_call_observed": "SETUP_DECRYPT_BEFORE" in debugger_text,
        "after_call_observed": "SETUP_DECRYPT_AFTER result=" in debugger_text,
        "stack_canary_failure_call_observed": "SETUP_STACK_CANARY_FAIL_CALL" in debugger_text,
        "guest_only": True,
    }
    print(json.dumps(result, indent=2))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guest-log", type=Path, required=True)
    parser.add_argument("--gdb-script", type=Path, required=True)
    parser.add_argument("--gdb-log", type=Path, required=True)
    parser.add_argument("--runner-log", type=Path, required=True)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    run(args.guest_log, args.gdb_script, args.gdb_log, args.runner_log,
        args.command)


if __name__ == "__main__":
    main()
