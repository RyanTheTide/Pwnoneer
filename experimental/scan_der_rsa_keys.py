#!/usr/bin/env python3
"""Find DER-encoded RSA public keys in local files or ZIP members, read-only.

This bounded structural scan does not find raw moduli, obfuscated keys or
keys generated at runtime. It reports key metadata and SHA-256, not key bytes.
"""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def scan_bytes(data: bytes, source: str, member: str | None) -> tuple[int, list[dict]]:
    candidates = 0
    keys = []
    position = 0
    while (position := data.find(b"\x30\x82", position)) >= 0:
        start = position
        position += 1
        if start + 4 > len(data):
            continue
        length = int.from_bytes(data[start + 2:start + 4], "big")
        if not 200 <= length <= 4096 or start + 4 + length > len(data):
            continue
        candidates += 1
        encoded = data[start:start + 4 + length]
        try:
            key = serialization.load_der_public_key(encoded)
        except (ValueError, TypeError):
            continue
        if isinstance(key, rsa.RSAPublicKey):
            canonical = key.public_bytes(serialization.Encoding.DER,
                                         serialization.PublicFormat.SubjectPublicKeyInfo)
            keys.append({"source": source, "member": member, "offset": start,
                         "bits": key.key_size, "exponent": key.public_numbers().e,
                         "der_sha256": hashlib.sha256(encoded).hexdigest(),
                         "canonical_spki_sha256": hashlib.sha256(canonical).hexdigest()})
    return candidates, keys


def scan(paths: list[Path], max_member_bytes: int) -> dict:
    inputs = []
    members_scanned = 0
    members_skipped = 0
    candidate_sequences = 0
    keys = []
    for path in paths:
        inputs.append({"name": path.name, "sha256": sha256(path)})
        if zipfile.is_zipfile(path):
            with zipfile.ZipFile(path) as archive:
                for item in archive.infolist():
                    if item.is_dir():
                        continue
                    if item.file_size > max_member_bytes:
                        members_skipped += 1
                        continue
                    data = archive.read(item)
                    count, found = scan_bytes(data, path.name, item.filename)
                    members_scanned += 1
                    candidate_sequences += count
                    keys.extend(found)
        else:
            if path.stat().st_size > max_member_bytes:
                members_skipped += 1
                continue
            count, found = scan_bytes(path.read_bytes(), path.name, None)
            members_scanned += 1
            candidate_sequences += count
            keys.extend(found)
    return {"inputs": inputs, "max_member_bytes": max_member_bytes,
            "members_scanned": members_scanned, "members_skipped": members_skipped,
            "der_candidate_sequences": candidate_sequences,
            "rsa_public_key_sequences": keys,
            "unique_rsa_public_key_count": len({key["canonical_spki_sha256"] for key in keys})}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument("--max-member-bytes", type=int, default=100_000_000)
    args = parser.parse_args()
    print(json.dumps(scan(args.files, args.max_member_bytes), indent=2))


if __name__ == "__main__":
    main()
