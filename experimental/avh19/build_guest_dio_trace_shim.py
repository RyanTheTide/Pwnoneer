#!/usr/bin/env python3
"""Build the exact AVH19 guest-only DIO instantiate trace library."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


INPUTS = {
    "bionic_libc": "38fe26eec934399fd60c6026b9e3b498824d610340d2d4e518fac176f031da27",
    "bionic_libdl": "1e44ed53cb5238de749d2f4cddc43bbe2026aa9d531a9c5446f39bbfe8c3aab6",
}


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build(compiler: Path, bionic_libc: Path, bionic_libdl: Path,
          output: Path, stub_audio_mute: bool = False,
          stub_smartphone_setup: bool = False,
          seed_bt_address: bool = False,
          trace_mfi_open: bool = False,
          model_mfi_i2c: bool = False) -> dict:
    if output.exists():
        raise FileExistsError(f"refusing to replace {output}")
    if trace_mfi_open and model_mfi_i2c:
        raise ValueError("choose either MFi open tracing or synthetic MFi I2C")
    for label, path in (("bionic_libc", bionic_libc), ("bionic_libdl", bionic_libdl)):
        actual = sha256(path)
        if actual != INPUTS[label]:
            raise ValueError(f"{label} SHA-256 mismatch: {actual}")
    source = Path(__file__).with_name("guest_dio_bt_seed.c" if seed_bt_address
                                     else "guest_dio_instantiate_trace.c")
    sources = [str(source)]
    if stub_audio_mute:
        sources.append(str(source.with_name("guest_audio_mute_stub.c")))
    if stub_smartphone_setup:
        sources.append(str(source.with_name("guest_setting_get_stub.c")))
    if trace_mfi_open:
        sources.append(str(source.with_name("guest_mfi_open_trace.c")))
    if model_mfi_i2c:
        sources.append(str(source.with_name("guest_mfi_i2c_model.c")))
    command = [str(compiler), "-shared", "-fPIC", "-mfloat-abi=softfp",
               "-fno-stack-protector", "-nostdlib", "-Wl,--hash-style=sysv",
               "-Wl,--allow-shlib-undefined", "-Wl,--no-as-needed",
               "-Wl,-soname,guest-dio-instantiate-trace.so", "-o", str(output),
               *sources, str(bionic_libc), str(bionic_libdl)]
    subprocess.run(command, check=True)
    elf = output.read_bytes()
    if elf[:5] != b"\x7fELF\x01" or int.from_bytes(elf[18:20], "little") != 40:
        raise ValueError("compiler output is not a 32-bit ARM ELF")
    dynamic = subprocess.run(["readelf", "-d", str(output)], check=True,
                             capture_output=True, text=True).stdout
    if "(HASH)" not in dynamic or "(GNU_HASH)" in dynamic:
        raise ValueError("guest Android 4.2 linker requires SysV ELF hash")
    for name in ("libc.so", "libdl.so"):
        if f"[{name}]" not in dynamic:
            raise ValueError(f"missing Android DT_NEEDED dependency: {name}")
    if stub_audio_mute or stub_smartphone_setup:
        symbols = subprocess.run(["readelf", "-Ws", str(output)], check=True,
                                 capture_output=True, text=True).stdout
        if stub_audio_mute and "_ZN7android10AudioTrack4muteEb" not in symbols:
            raise ValueError("guest audio mute shim symbol missing")
        if (stub_smartphone_setup and
                "_ZN7android19SettingServerClient22getSmartphoneSetupTypeERiS1_"
                not in symbols):
            raise ValueError("guest smartphone setup shim symbol missing")
    return {"output_sha256": sha256(output), "bionic_libc_sha256": INPUTS["bionic_libc"],
            "bionic_libdl_sha256": INPUTS["bionic_libdl"], "guest_only": True,
            "audio_mute_stub": stub_audio_mute,
            "smartphone_setup_stub": stub_smartphone_setup,
            "synthetic_bt_address": seed_bt_address,
            "trace_mfi_open": trace_mfi_open,
            "model_mfi_i2c": model_mfi_i2c}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", required=True, type=Path)
    parser.add_argument("--bionic-libc", required=True, type=Path)
    parser.add_argument("--bionic-libdl", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--stub-audio-mute", action="store_true",
                        help="emulate the failing AudioTrack::mute call in the guest only")
    parser.add_argument("--stub-smartphone-setup", action="store_true",
                        help="return guest wireless setup type 2 from the stock getter boundary")
    parser.add_argument("--seed-bt-address", action="store_true",
                        help="supply a synthetic Bluetooth address inside guest DIOManager")
    parser.add_argument("--trace-mfi-open", action="store_true",
                        help="trace guest attempts to open /dev/i2c-1")
    parser.add_argument("--model-mfi-i2c", action="store_true",
                        help="supply synthetic guest-only MFi certificate/signature I2C responses")
    args = parser.parse_args()
    print(json.dumps(build(args.compiler, args.bionic_libc, args.bionic_libdl,
                           args.output, args.stub_audio_mute,
                           args.stub_smartphone_setup, args.seed_bt_address,
                           args.trace_mfi_open, args.model_mfi_i2c), indent=2))


if __name__ == "__main__":
    main()
