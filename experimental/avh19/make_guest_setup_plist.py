#!/usr/bin/env python3
"""Create a tiny normal/one-byte-long SETUP control plist for isolated QEMU."""

import argparse
import hashlib
import json
import plistlib
from pathlib import Path


def create(output: Path, key_length: int, canary_boundary: bool = False) -> dict:
    if output.exists():
        raise FileExistsError(f"refusing to replace {output}")
    if key_length not in (16, 17) and not (key_length == 160 and canary_boundary):
        raise ValueError("this guest control accepts 16/17, or 160 with --canary-boundary")
    body = plistlib.dumps({"name": "PwnoneerGuest", "et": 16,
                          "ekey": bytes([0x5a]) * key_length,
                          "eiv": bytes(16)}, fmt=plistlib.FMT_BINARY)
    output.write_bytes(body)
    return {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
            "encrypted_key_bytes": key_length, "guest_only": True,
            "canary_boundary": canary_boundary}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--key-length", required=True, type=int)
    parser.add_argument("--canary-boundary", action="store_true",
                        help="allow the isolated 160-byte stack-canary check")
    args = parser.parse_args()
    print(json.dumps(create(args.output, args.key_length,
                            args.canary_boundary), indent=2))


if __name__ == "__main__":
    main()
