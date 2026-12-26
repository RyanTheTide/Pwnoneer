#!/usr/bin/env python3
"""Compare a Pioneer OTA family's first chunks with a local reference update.

Fetches only public index, manifests and the first split chunk for each model.
No firmware bytes are saved. Matching later manifest CRCs are useful grouping
evidence, but they do not prove full payload identity.
"""

import argparse
import concurrent.futures
import hashlib
import json
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path


HOST = "firmware.pofmobilethings.com"
FIRST_CHUNK = 8 * 1024 * 1024


def fetch(url: str, limit: int) -> bytes:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.netloc != HOST:
        raise ValueError(f"unexpected firmware host: {url}")
    with urllib.request.urlopen(url, timeout=60) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"response exceeds {limit} bytes: {url}")
    return data


def reference_prefix(path: Path, member: str | None) -> tuple[bytes, int]:
    if member:
        with zipfile.ZipFile(path) as archive:
            length = archive.getinfo(member).file_size
            with archive.open(member) as stream:
                prefix = stream.read(FIRST_CHUNK)
    else:
        length = path.stat().st_size
        with path.open("rb") as stream:
            prefix = stream.read(FIRST_CHUNK)
    if len(prefix) != FIRST_CHUNK or prefix[:4] not in (b"20MD", b"23MD", b"24MD"):
        raise ValueError("reference lacks a complete MD first chunk")
    if int.from_bytes(prefix[12:16], "little") != length:
        raise ValueError("reference header size differs from file size")
    return prefix, length


def inspect_one(entry: dict, prefix: bytes, length: int) -> dict:
    manifest_url = entry["split_conf_url"]
    manifest_bytes = fetch(manifest_url, 1024 * 1024)
    manifest = json.loads(manifest_bytes.decode("utf-8-sig"))["DOCUMENT"]
    info = manifest["FILE"]
    chunks = info["SplitFile"]
    if (int(info["FILE_SIZE"]) != length or
            int(info["SPLIT_FILE_NUM"]) != len(chunks) or
            int(chunks[0]["SPLIT_FILE_SIZE"]) != FIRST_CHUNK):
        raise ValueError(f"inconsistent manifest: {manifest_url}")
    root = manifest["HEADER"]["ROOT_PATH"]
    chunk_url = urllib.parse.urljoin(root, chunks[0]["SPLIT_FILE_NAME"])
    first = fetch(chunk_url, FIRST_CHUNK)
    if len(first) != FIRST_CHUNK or first[:4] != prefix[:4]:
        raise ValueError(f"unexpected first chunk: {chunk_url}")
    later_crcs = [chunk["SPLIT_FILE_CRC"] for chunk in chunks[1:]]
    return {
        "target": entry["target_name"],
        "shipment": entry["shipment_name"],
        "version": entry["version"],
        "program_name": info["FILE_NAME"],
        "manifest_url": manifest_url,
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "first_chunk_sha256": hashlib.sha256(first).hexdigest(),
        "first_chunk_payload_matches_reference_from_0x200": first[512:] == prefix[512:],
        "chunk_count": len(chunks),
        "later_chunk_crc_list_sha256": hashlib.sha256(
            json.dumps(later_crcs, separators=(",", ":")).encode()).hexdigest(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary_url", help="Pioneer SummaryInfo.json HTTPS URL")
    parser.add_argument("reference", type=Path, help="local direct .avh or ZIP")
    parser.add_argument("--reference-zip-member", help="member name for a ZIP reference")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if not 1 <= args.workers <= 8:
        parser.error("--workers must be between 1 and 8")
    prefix, length = reference_prefix(args.reference, args.reference_zip_member)
    summary_bytes = fetch(args.summary_url, 1024 * 1024)
    entries = json.loads(summary_bytes.decode("utf-8-sig"))["model_info"]
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(lambda entry: inspect_one(entry, prefix, length), entries))
    print(json.dumps({
        "summary_url": args.summary_url,
        "summary_sha256": hashlib.sha256(summary_bytes).hexdigest(),
        "reference_first_chunk_sha256": hashlib.sha256(prefix).hexdigest(),
        "reference_bytes": length,
        "entries": rows,
    }, indent=2))


if __name__ == "__main__":
    main()
