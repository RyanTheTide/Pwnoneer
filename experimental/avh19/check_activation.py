#!/usr/bin/env python3
"""Verify the AVH-Z9200DAB 1.07 DIO activation call chain offline.

Input is the user-extracted stock libdioserver.so, never a bundled firmware
file. This checks call sites in one exact binary; it does not activate CarPlay.
"""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path


EXPECTED_SHA256 = "63dac7240c322f88ca5b281304f3686ca44c6d365775dfdb61c0e6e30507ef06"
CALLS = {
    "wired_iap2_connect_to_start": (0x2D968, 0x2CDAC),
    "wifi_iap2_connect_to_start": (0x2EB62, 0x2CDAC),
    "start_to_certification": (0x2CE5C, 0x23F84),
    "certification_to_airplay_client": (0x23FF2, 0x3B8A0),
    "airplay_client_to_dio_init": (0x3BAEC, 0x21314),
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("libdioserver", type=Path)
    args = parser.parse_args()
    digest = hashlib.sha256(args.libdioserver.read_bytes()).hexdigest()
    if digest != EXPECTED_SHA256:
        raise SystemExit(f"wrong libdioserver.so SHA-256: {digest}")

    disassembly = subprocess.run(
        ["objdump", "-d", "-M", "force-thumb", str(args.libdioserver)],
        check=True, capture_output=True, text=True,
    ).stdout
    verified = {}
    for name, (site, target) in CALLS.items():
        pattern = rf"(?m)^\s*{site:x}:.*\bblx?\s+{target:x}\s+<"
        if not re.search(pattern, disassembly):
            raise SystemExit(f"missing stock call: {name} at 0x{site:x}")
        verified[name] = {"call_site": hex(site), "target": hex(target)}

    # The certification function has a readiness-byte early return before
    # startAppleDio; merely loading DIOPlayer cannot prove this branch ran.
    if not re.search(r"(?m)^\s*23faa:.*\bcbz\s+r3,\s*24016\s+<", disassembly):
        raise SystemExit("missing stock certification readiness gate")

    print(json.dumps({
        "libdioserver_sha256": digest,
        "verified_calls": verified,
        "certification_readiness_gate": {"site": "0x23faa", "early_return": "0x24016"},
        "runtime_activation_proved": False,
    }, indent=2))


if __name__ == "__main__":
    main()
