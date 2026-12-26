#!/usr/bin/env python3
"""Build the hash-pinned, guest-only stock AirPlay AES boundary probe."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


INPUTS = {
    "libc.so": "38fe26eec934399fd60c6026b9e3b498824d610340d2d4e518fac176f031da27",
    "libairplay.so": "47df6cf02e25e2a9fc2917b1b3105a524c90091f5c8f981f890fc898e560c88e",
}


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build(compiler: Path, libc: Path, libairplay: Path, output: Path) -> dict:
    if output.exists():
        raise FileExistsError(f"refusing to replace {output}")
    for name, path in (("libc.so", libc), ("libairplay.so", libairplay)):
        if sha256(path) != INPUTS[name]:
            raise ValueError(f"{name} SHA-256 mismatch")
    source = Path(__file__).with_name("guest_aes_boundary_probe.c")
    command = [str(compiler), "-shared", "-fPIC", "-mfloat-abi=softfp",
               "-fno-stack-protector", "-nostdlib", "-Wl,--hash-style=sysv",
               "-Wl,--allow-shlib-undefined", "-Wl,--no-as-needed",
               "-Wl,-soname,guest-aes-boundary-probe.so", "-o", str(output),
               str(source), str(libc), str(libairplay)]
    subprocess.run(command, check=True)
    elf = output.read_bytes()
    if elf[:5] != b"\x7fELF\x01" or int.from_bytes(elf[18:20], "little") != 40:
        raise ValueError("compiler output is not a 32-bit ARM ELF")
    dynamic = subprocess.run(["readelf", "-d", str(output)], check=True,
                             capture_output=True, text=True).stdout
    if "(HASH)" not in dynamic or "(GNU_HASH)" in dynamic:
        raise ValueError("guest Android 4.2 linker requires SysV ELF hash")
    for name in INPUTS:
        if f"[{name}]" not in dynamic:
            raise ValueError(f"missing Android DT_NEEDED dependency: {name}")
    return {"output_sha256": sha256(output), "inputs_sha256": INPUTS,
            "guest_only": True, "network_reachability_proved": False}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", required=True, type=Path)
    parser.add_argument("--libc", required=True, type=Path)
    parser.add_argument("--libairplay", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.compiler, args.libc, args.libairplay,
                           args.output), indent=2))


if __name__ == "__main__":
    main()
