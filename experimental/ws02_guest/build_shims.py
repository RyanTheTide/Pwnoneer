#!/usr/bin/env python3
"""Build guest-only ARM hard-float models for the WS02 QEMU experiment."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


SOURCES = {
    "cp_mfi_hf.so": "cp_mfi_stub.c",
    "cp_mmio_hf.so": "cp_mmio.c",
    "cp_start_hf.so": "cp_start_hf.c",
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cc", required=True, help="ARM hard-float cross compiler")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    source_dir = Path(__file__).resolve().parent
    hashes = {}
    for output, name in SOURCES.items():
        path = args.output_dir / output
        subprocess.run([args.cc, "-mfloat-abi=hard", "-fPIC", "-shared",
                        "-nostdlib", "-fno-stack-protector", "-o",
                        str(path), str(source_dir / name)], check=True)
        with path.open("rb") as stream:
            hashes[output] = hashlib.file_digest(stream, "sha256").hexdigest()
    print(json.dumps(hashes, indent=2))


if __name__ == "__main__":
    main()
