#!/usr/bin/env python3
"""Verify an exact AVH18 or AVH19 DIO activation call chain offline.

Input is the user-extracted stock libdioserver.so, never a bundled firmware
file. This checks call sites in one exact binary; it does not activate CarPlay.
"""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path


SMARTPHONE_SHA256 = "06da4f49bb266a0fe586bc1d4b0fa011c7af3b23c5c3395f6503590b5c9642a2"
PROFILES = {
    "avh18-z9150-1.08": {
        "libdioserver_sha256": "da55cfab8e14111a6e8c2f8f0563be9fc5579436b192b062185d9fdf9fd36aec",
        "calls": {
            "resume_to_do_init": (0x2CB02, 0x2C388),
            "do_init_to_iap2_wrapper_init": (0x2C656, 0x3056E),
            "wired_device_status_to_connect": (0x30546, 0x2D800),
            "wifi_device_status_to_connect": (0x3050C, 0x2EA90),
            "iap2_wrapper_to_ios_interface": (0x305CA, 0x20E04),
            "wired_iap2_connect_to_start": (0x2D960, 0x2CDA4),
            "wifi_iap2_connect_to_start": (0x2EB5A, 0x2CDA4),
            "start_to_certification": (0x2CE54, 0x23F84),
            "certification_to_airplay_client": (0x23FF2, 0x3B898),
            "airplay_client_to_dio_init": (0x3BAE4, 0x21314),
        },
    },
    "avh19-z9200-1.07": {
        "libdioserver_sha256": "63dac7240c322f88ca5b281304f3686ca44c6d365775dfdb61c0e6e30507ef06",
        "calls": {
            "resume_to_do_init": (0x2CB0A, 0x2C390),
            "do_init_to_iap2_wrapper_init": (0x2C65E, 0x30576),
            "wired_device_status_to_connect": (0x3054E, 0x2D808),
            "wifi_device_status_to_connect": (0x30514, 0x2EA98),
            "iap2_wrapper_to_ios_interface": (0x305D2, 0x20E04),
            "wired_iap2_connect_to_start": (0x2D968, 0x2CDAC),
            "wifi_iap2_connect_to_start": (0x2EB62, 0x2CDAC),
            "start_to_certification": (0x2CE5C, 0x23F84),
            "certification_to_airplay_client": (0x23FF2, 0x3B8A0),
            "airplay_client_to_dio_init": (0x3BAEC, 0x21314),
        },
    },
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("libdioserver", type=Path)
    parser.add_argument("--profile", choices=sorted(PROFILES),
                        default="avh19-z9200-1.07")
    parser.add_argument("--smartphone-player", type=Path,
                        help="also verify the stock IOSMgr initialization call")
    args = parser.parse_args()
    profile = PROFILES[args.profile]
    digest = hashlib.sha256(args.libdioserver.read_bytes()).hexdigest()
    if digest != profile["libdioserver_sha256"]:
        raise SystemExit(f"wrong libdioserver.so SHA-256: {digest}")

    disassembly = subprocess.run(
        ["objdump", "-d", "-M", "force-thumb", str(args.libdioserver)],
        check=True, capture_output=True, text=True,
    ).stdout
    verified = {}
    for name, (site, target) in profile["calls"].items():
        pattern = rf"(?m)^\s*{site:x}:.*\bblx?\s+{target:x}\s+<"
        if not re.search(pattern, disassembly):
            raise SystemExit(f"missing stock call: {name} at 0x{site:x}")
        verified[name] = {"call_site": hex(site), "target": hex(target)}

    # The certification function has a readiness-byte early return before
    # startAppleDio; merely loading DIOPlayer cannot prove this branch ran.
    if not re.search(r"(?m)^\s*23faa:.*\bcbz\s+r3,\s*24016\s+<", disassembly):
        raise SystemExit("missing stock certification readiness gate")

    result = {
        "profile": args.profile,
        "libdioserver_sha256": digest,
        "verified_calls": verified,
        "certification_readiness_gate": {"site": "0x23faa", "early_return": "0x24016"},
        "runtime_activation_proved": False,
    }
    if args.smartphone_player:
        player_digest = hashlib.sha256(args.smartphone_player.read_bytes()).hexdigest()
        if player_digest != SMARTPHONE_SHA256:
            raise SystemExit(f"wrong SMARTPHONEPlayer SHA-256: {player_digest}")
        player_disassembly = subprocess.run(
            ["objdump", "-d", "-M", "force-thumb", str(args.smartphone_player)],
            check=True, capture_output=True, text=True,
        ).stdout
        if not re.search(r"(?m)^\s*2bfc:.*\bblx\s+2370\s+<", player_disassembly):
            raise SystemExit("missing stock IOSMgr::initInstance call")
        result["smartphone_player_sha256"] = player_digest
        result["smartphone_iosmgr_init_call"] = "0x2bfc -> 0x2370"
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
