#!/usr/bin/env python3
"""Fingerprint official Pioneer update ZIPs without extracting vendor files.

Outputs JSON for exact package and payload grouping. A matching payload is
analysis evidence, not permission to cross-flash or install on another model.
"""

import argparse
import hashlib
import json
import shutil
import tempfile
import zipfile
from pathlib import Path


def digest(stream, skip=0):
    head = stream.read(768)
    if skip < len(head):
        first = head[skip:]
    else:
        remaining = skip - len(head)
        while remaining:
            chunk = stream.read(min(1024 * 1024, remaining))
            if not chunk:
                raise ValueError("payload offset exceeds file size")
            remaining -= len(chunk)
        first = b""
    h = hashlib.sha256(first)
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        h.update(chunk)
    return head, h.hexdigest()


def identity(head):
    magic = head[:4].decode("ascii", "replace")
    result = {"magic": magic}
    if len(magic) == 4 and magic[:2].isdigit() and magic[2:] == "MD":
        result["model"] = head[20:52].split(b"\0")[0].decode("ascii", "replace")
        result["family"] = head[53:69].split(b"\0")[0].decode("ascii", "replace")
        if len(head) >= 512:
            result["header_sha256_0_100"] = hashlib.sha256(head[:256]).hexdigest()
            result["block_sha256_100_200"] = hashlib.sha256(head[256:512]).hexdigest()
        if len(head) >= 768:
            result["block_sha256_200_300"] = hashlib.sha256(head[512:768]).hexdigest()
    return result


def nested_update(stream, depth):
    with tempfile.TemporaryFile() as temp:
        shutil.copyfileobj(stream, temp)
        temp.seek(0)
        if not zipfile.is_zipfile(temp):
            temp.seek(0, 2)
            size = temp.tell()
            temp.seek(0)
            head, payload = digest(temp, 512 if size >= 512 else 0)
            return {"container": "plain", **identity(head),
                    "payload_sha256_from_512" if size >= 512 else "sha256": payload}
        with zipfile.ZipFile(temp) as archive:
            members = []
            for entry in archive.infolist():
                if entry.is_dir() or entry.filename.startswith("__MACOSX/"):
                    continue
                item = {"name": entry.filename, "bytes": entry.file_size}
                if depth < 3 and entry.filename.lower().endswith((".zip", ".avh")):
                    with archive.open(entry) as member:
                        item.update(nested_update(member, depth + 1))
                elif entry.filename.endswith((".DAT", "CUST_PIO.BIN")):
                    with archive.open(entry) as member:
                        head, payload = digest(member, 512)
                    item.update({**identity(head), "payload_sha256_from_512": payload})
                members.append(item)
            return {"container": "zip", "members": members}


def inspect(path):
    with path.open("rb") as package:
        _, package_sha = digest(package)
    result = {"file": str(path), "bytes": path.stat().st_size,
              "sha256": package_sha, "members": []}
    with zipfile.ZipFile(path) as archive:
        for entry in archive.infolist():
            if entry.is_dir() or entry.filename.startswith("__MACOSX/"):
                continue
            item = {"name": entry.filename, "bytes": entry.file_size}
            if entry.filename.endswith("CUST_PIO.BIN"):
                with archive.open(entry) as member:
                    head, sha = digest(member)
                item.update({"magic": head[:6].decode("ascii", "replace"), "sha256": sha})
            elif entry.filename.lower().endswith((".avh", ".zip")):
                with archive.open(entry) as member:
                    item.update(nested_update(member, 1))
            result["members"].append(item)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packages", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps([inspect(p) for p in args.packages], indent=2))


if __name__ == "__main__":
    main()
