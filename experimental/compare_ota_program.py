#!/usr/bin/env python3
"""Hash and compare a complete Pioneer OTA program with a local MD update.

Reads the split files named by one public CNF manifest in numeric order.
Firmware bytes are compared in memory and are never written to the repo.
"""

import argparse
import contextlib
import hashlib
import json
import time
import urllib.parse
import urllib.error
import urllib.request
import zipfile
from pathlib import Path


HOST = "firmware.pofmobilethings.com"
MAX_CHUNK = 16 * 1024 * 1024


def fetch(url: str, limit: int) -> bytes:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.netloc != HOST:
        raise ValueError(f"unexpected firmware host: {url}")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=90) as response:
                data = response.read(limit + 1)
            break
        except urllib.error.HTTPError:
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionResetError):
            if attempt == 2:
                raise
            time.sleep(attempt + 1)
    if len(data) > limit:
        raise ValueError(f"response exceeds {limit} bytes: {url}")
    return data


def compare(manifest_url: str, reference: Path, member: str | None) -> dict:
    manifest_bytes = fetch(manifest_url, 1024 * 1024)
    document = json.loads(manifest_bytes.decode("utf-8-sig"))["DOCUMENT"]
    info = document["FILE"]
    chunks = info["SplitFile"]
    expected_size = int(info["FILE_SIZE"])
    if len(chunks) != int(info["SPLIT_FILE_NUM"]):
        raise ValueError("manifest split count mismatch")
    with contextlib.ExitStack() as stack:
        if member:
            archive = stack.enter_context(zipfile.ZipFile(reference))
            reference_size = archive.getinfo(member).file_size
            stream = stack.enter_context(archive.open(member))
        else:
            reference_size = reference.stat().st_size
            stream = stack.enter_context(reference.open("rb"))
        if reference_size != expected_size:
            raise ValueError("reference and OTA program lengths differ")
        full = hashlib.sha256()
        reference_full = hashlib.sha256()
        payload = hashlib.sha256()
        reference_payload = hashlib.sha256()
        equal = True
        total = 0
        root = document["HEADER"]["ROOT_PATH"]
        for number, chunk in enumerate(chunks):
            name = chunk["SPLIT_FILE_NAME"]
            if name != f"{info['FILE_NAME']}.{number:03d}":
                raise ValueError(f"out-of-order chunk: {name}")
            size = int(chunk["SPLIT_FILE_SIZE"])
            if not 0 < size <= MAX_CHUNK:
                raise ValueError(f"invalid split size: {size}")
            data = fetch(urllib.parse.urljoin(root, name), size)
            if len(data) != size:
                raise ValueError(f"short split: {name}")
            other = stream.read(size)
            if len(other) != size:
                raise ValueError("short reference program")
            full.update(data)
            reference_full.update(other)
            skip = max(0, 512 - total)
            payload.update(data[skip:])
            reference_payload.update(other[skip:])
            if data[skip:] != other[skip:]:
                equal = False
            total += size
        if total != expected_size or stream.read(1):
            raise ValueError("total length mismatch")
    return {
        "manifest_url": manifest_url,
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "program_name": info["FILE_NAME"],
        "program_bytes": total,
        "chunk_count": len(chunks),
        "ota_program_sha256": full.hexdigest(),
        "reference_program_sha256": reference_full.hexdigest(),
        "ota_payload_sha256_from_0x200": payload.hexdigest(),
        "reference_payload_sha256_from_0x200": reference_payload.hexdigest(),
        "every_byte_from_0x200_matches": equal,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest_url")
    parser.add_argument("reference", type=Path)
    parser.add_argument("--reference-zip-member")
    args = parser.parse_args()
    print(json.dumps(compare(args.manifest_url, args.reference,
                             args.reference_zip_member), indent=2))


if __name__ == "__main__":
    main()
