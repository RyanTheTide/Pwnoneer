#!/usr/bin/env python3
"""Check the exact stock AirPlay encrypted-key output path without running it."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path


LIBAIRPLAY_SHA256 = "47df6cf02e25e2a9fc2917b1b3105a524c90091f5c8f981f890fc898e560c88e"
SITES = {
    "get_ekey_data": ("77f72", r"\bbl\s+4f1d4\s+<CFDictionaryGetData>"),
    "read_ekey_length": ("77f88", r"\bldr(?:\.w)?\s+r2,\s*\[sp,\s*#60\]"),
    "stack_output_at_0x50": ("77f8a", r"\badd\s+r3,\s*sp,\s*#80"),
    "decrypt_with_ekey_length": ("77f8c", r"\bbl\s+3e4f0\s+<MFiSAP_Decrypt>"),
    "et_16_check": ("77f7c", r"\bcmp\s+r7,\s*#16"),
    "output_zero_begin": ("77fdc", r"\badd\s+r3,\s*sp,\s*#80"),
    "output_zero_end": ("77fde", r"\badd\s+r2,\s*sp,\s*#96"),
    "output_zero_limit": ("77fe8", r"\bcmp\s+r3,\s*r2"),
    "ctr_output_forward": ("3e50c", r"\bb\.w\s+43860\s+<AES_CTR_Update>"),
    "stack_canary_failure": ("78114", r"\bblx\s+135dc\s+<__stack_chk_fail@plt>"),
}


def check(path: Path) -> dict:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != LIBAIRPLAY_SHA256:
        raise ValueError("libairplay.so SHA-256 mismatch")
    disassembly = subprocess.run(["objdump", "-d", "-M", "force-thumb", str(path)],
                                 check=True, capture_output=True, text=True).stdout
    verified = {}
    for name, (address, instruction) in SITES.items():
        if not re.search(rf"(?m)^\s*{address}:.*{instruction}", disassembly):
            raise ValueError(f"missing exact stock instruction: {name} at 0x{address}")
        verified[name] = "0x" + address
    return {
        "libairplay_sha256": digest,
        "verified_sites": verified,
        "observed_pattern": "the SETUP path forwards the ekey data length to MFiSAP_Decrypt with a stack output pointer at sp+0x50; the wrapper forwards it to AES_CTR_Update",
        "stack_canary_in_handler": True,
        "network_reachability_proved": False,
        "cve_attribution_proved": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("libairplay", type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.libairplay), indent=2))


if __name__ == "__main__":
    main()
