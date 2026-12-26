#!/usr/bin/env python3
"""Build the exact AVH19 guest-only synthetic iAP2 status probe."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


INPUTS = {
    "bionic_libc": "38fe26eec934399fd60c6026b9e3b498824d610340d2d4e518fac176f031da27",
    "libiosmgr": "2d89ad06e35d1dc446a28b1c0051ae478172f198984587da6f13e3c6f7e336a1",
}


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build(compiler: Path, bionic_libc: Path, libiosmgr: Path, output: Path) -> dict:
    if output.exists():
        raise FileExistsError(f"refusing to replace {output}")
    for label, path in (("bionic_libc", bionic_libc), ("libiosmgr", libiosmgr)):
        actual = sha256(path)
        if actual != INPUTS[label]:
            raise ValueError(f"{label} SHA-256 mismatch: {actual}")
    source = Path(__file__).with_name("guest_ios_status_shim.c")
    command = [str(compiler), "-shared", "-fPIC", "-mfloat-abi=softfp",
               "-fno-stack-protector", "-nostdlib", "-Wl,--hash-style=sysv",
               "-Wl,--allow-shlib-undefined", "-Wl,--no-as-needed",
               "-Wl,-soname,guest-ios-status-shim.so", "-o", str(output),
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
            "libiosmgr_sha256": INPUTS["libiosmgr"], "guest_only": True}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", required=True, type=Path)
    parser.add_argument("--bionic-libc", required=True, type=Path)
    parser.add_argument("--libiosmgr", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.compiler, args.bionic_libc, args.libiosmgr,
                           args.output), indent=2))


if __name__ == "__main__":
    main()
