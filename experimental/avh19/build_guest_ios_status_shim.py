#!/usr/bin/env python3
"""Build a hash-pinned AVH18/19 guest-only synthetic iAP2 status probe."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


INPUTS = {
    "bionic_libc": "38fe26eec934399fd60c6026b9e3b498824d610340d2d4e518fac176f031da27",
}
IOSMGR_PROFILES = {
    "avh18-avic18": "9643a90d30e65d570adf7f321d90378c49412993a16b91b8f2ef6d05bf9891d5",
    "avh19-avic19-avic20": "2d89ad06e35d1dc446a28b1c0051ae478172f198984587da6f13e3c6f7e336a1",
}


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build(compiler: Path, bionic_libc: Path, libiosmgr: Path, output: Path,
          mark_carplay_ready: bool = False, delay_seconds: int = 14,
          profile: str = "avh19-avic19-avic20") -> dict:
    if output.exists():
        raise FileExistsError(f"refusing to replace {output}")
    if not 1 <= delay_seconds <= 120 or (delay_seconds != 14 and not mark_carplay_ready):
        raise ValueError("delay must be 1–120 seconds and requires --mark-carplay-ready")
    if profile not in IOSMGR_PROFILES:
        raise ValueError("unknown iAP2 manager profile")
    if sha256(bionic_libc) != INPUTS["bionic_libc"]:
        raise ValueError("bionic libc SHA-256 mismatch")
    if sha256(libiosmgr) != IOSMGR_PROFILES[profile]:
        raise ValueError("libiosmgr SHA-256 mismatch for selected profile")
    source = Path(__file__).with_name("guest_ios_ready_shim.c" if mark_carplay_ready
                                     else "guest_ios_status_shim.c")
    command = [str(compiler), "-shared", "-fPIC", "-mfloat-abi=softfp",
               "-fno-stack-protector", "-nostdlib", "-Wl,--hash-style=sysv",
               "-Wl,--allow-shlib-undefined", "-Wl,--no-as-needed",
               "-Wl,-soname,guest-ios-status-shim.so"]
    if mark_carplay_ready:
        command.append(f"-DGUEST_DELAY_SECONDS={delay_seconds}")
    command += ["-o", str(output),
               str(source), str(bionic_libc), str(libiosmgr)]
    subprocess.run(command, check=True)
    elf = output.read_bytes()
    if elf[:5] != b"\x7fELF\x01" or int.from_bytes(elf[18:20], "little") != 40:
        raise ValueError("compiler output is not a 32-bit ARM ELF")
    dynamic = subprocess.run(["readelf", "-d", str(output)], check=True,
                             capture_output=True, text=True).stdout
    if "(HASH)" not in dynamic or "(GNU_HASH)" in dynamic:
        raise ValueError("guest Android 4.2 linker requires SysV ELF hash")
    for name in ("libc.so", "libiosmgr.so"):
        if f"[{name}]" not in dynamic:
            raise ValueError(f"missing Android DT_NEEDED dependency: {name}")
    return {"output_sha256": sha256(output), "bionic_libc_sha256": INPUTS["bionic_libc"],
            "libiosmgr_sha256": IOSMGR_PROFILES[profile], "profile": profile,
            "guest_only": True,
            "mark_carplay_ready": mark_carplay_ready, "delay_seconds": delay_seconds}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", required=True, type=Path)
    parser.add_argument("--bionic-libc", required=True, type=Path)
    parser.add_argument("--libiosmgr", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--mark-carplay-ready", action="store_true",
                        help="guest-only authenticated-state bit and status readback")
    parser.add_argument("--delay-seconds", type=int, default=14,
                        help="guest-only event delay, 14 normally or longer for GDB")
    parser.add_argument("--profile", choices=sorted(IOSMGR_PROFILES),
                        default="avh19-avic19-avic20")
    args = parser.parse_args()
    print(json.dumps(build(args.compiler, args.bionic_libc, args.libiosmgr,
                           args.output, args.mark_carplay_ready,
                           args.delay_seconds, args.profile), indent=2))


if __name__ == "__main__":
    main()
