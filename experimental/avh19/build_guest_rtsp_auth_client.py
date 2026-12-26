#!/usr/bin/env python3
"""Build the bounded, static ARM /auth-setup control client for QEMU only."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


def build(compiler: Path, sysroot: Path, output: Path,
          setup_client: bool = False) -> dict:
    if output.exists():
        raise FileExistsError(f"refusing to replace {output}")
    source = Path(__file__).with_name("guest_rtsp_setup_client.c" if setup_client
                                     else "guest_rtsp_auth_client.c")
    command = [str(compiler), f"--sysroot={sysroot}", "-static", "-O2",
               "-o", str(output), str(source)]
    subprocess.run(command, check=True)
    elf = output.read_bytes()
    if elf[:5] != b"\x7fELF\x01" or int.from_bytes(elf[18:20], "little") != 40:
        raise ValueError("compiler output is not a 32-bit ARM ELF")
    segments = subprocess.run(["readelf", "-l", str(output)], check=True,
                              capture_output=True, text=True).stdout
    if "INTERP" in segments or "DYNAMIC" in segments:
        raise ValueError("guest control client must be statically linked")
    return {"output_sha256": hashlib.sha256(elf).hexdigest(),
            "guest_only": True, "request_body_bytes": 33,
            "can_send_setup": setup_client,
            "setup_key_lengths": [16, 17, 160] if setup_client else [],
            "allows_one_byte_long_key": setup_client}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", required=True, type=Path)
    parser.add_argument("--sysroot", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--setup-client", action="store_true",
                        help="compile the bounded SETUP control client")
    args = parser.parse_args()
    print(json.dumps(build(args.compiler, args.sysroot, args.output,
                           args.setup_client), indent=2))


if __name__ == "__main__":
    main()
