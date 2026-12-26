#!/usr/bin/env python3
"""Verify modeled Gemini update checks on an official Pioneer ZIP, read-only.

The check layout and Qt5 salted-MD5 behavior were reported by the independent
W3050NEX firmware project (MIT-licensed tooling). Matching a stock package
does not prove that a modified update will flash or boot on another model.
"""

import argparse
import hashlib
import json
import struct
import zipfile
import zlib
from pathlib import Path


SALT = "Techwinsz#*0825"
UIMAGE_MAGIC = bytes.fromhex("27051956")
CHUNK = 0x200000


def qt5_text_from_digest(raw: bytes) -> str:
    """Model QString::fromUtf8(const char*) on a raw MD5 digest."""
    raw = raw.split(b"\x00", 1)[0]
    output = []
    index = 0
    while index < len(raw):
        lead = raw[index]
        if lead < 0x80:
            output.append(chr(lead))
            index += 1
            continue
        if 0xC2 <= lead <= 0xDF:
            needed, value, minimum = 1, lead & 0x1F, 0x80
        elif 0xE0 <= lead <= 0xEF:
            needed, value, minimum = 2, lead & 0x0F, 0x800
        elif 0xF0 <= lead <= 0xF4:
            needed, value, minimum = 3, lead & 0x07, 0x10000
        else:
            output.append("\ufffd")
            index += 1
            continue
        end = index + needed + 1
        if end > len(raw) or any(raw[pos] & 0xC0 != 0x80
                                  for pos in range(index + 1, end)):
            output.append("\ufffd")
            index += 1
            continue
        for pos in range(index + 1, end):
            value = value << 6 | raw[pos] & 0x3F
        if value < minimum or 0xD800 <= value <= 0xDFFF or value > 0x10FFFF:
            output.append("\ufffd")
            index += 1
            continue
        output.append(chr(value))
        index = end
    return "".join(output)


def partition_checks(image: bytes) -> list[dict]:
    checks = []
    for entry in range(0xC80, 0x2000, 0x80):
        name = image[entry:entry + 32].split(b"\0", 1)[0].decode("ascii", "replace")
        if not name:
            continue
        start, size = struct.unpack_from("<II", image, entry + 0x44)
        stored = image[entry + 0x20:entry + 0x40].decode("ascii", "replace")
        begin, end = start + 1024, start + 1024 + size
        if end > len(image):
            raise ValueError(f"partition {name} extends beyond update image")
        actual = hashlib.md5(image[begin:end]).hexdigest()
        checks.append({"name": name, "offset": start, "payload_bytes": size,
                       "md5_match": actual == stored})
    if not checks:
        raise ValueError("Gemini partition table is empty")
    return checks


def script_checks(image: bytes) -> tuple[list[dict], bytes]:
    found = []
    cursor = 0
    main_data = b""
    while True:
        cursor = image.find(UIMAGE_MAGIC, cursor)
        if cursor < 0:
            break
        header = image[cursor:cursor + 64]
        if len(header) == 64:
            size = struct.unpack_from(">I", header, 12)[0]
            name = header[32:64].split(b"\0", 1)[0].decode("ascii", "replace")
            if header[30] == 6 and name in ("Init update script", "main update script"):
                end = cursor + 64 + size
                if end > len(image):
                    raise ValueError(f"{name} extends beyond update image")
                zeroed = bytearray(header)
                zeroed[4:8] = bytes(4)
                header_ok = zlib.crc32(zeroed) & 0xFFFFFFFF == struct.unpack_from(">I", header, 4)[0]
                payload = image[cursor + 64:end]
                data_ok = zlib.crc32(payload) & 0xFFFFFFFF == struct.unpack_from(">I", header, 24)[0]
                found.append({"name": name, "offset": cursor, "payload_bytes": size,
                              "header_crc_match": header_ok, "data_crc_match": data_ok})
                if name == "main update script":
                    main_data = payload
        cursor += 1
    if len(found) != 2 or not main_data:
        raise ValueError("expected one init and one main update script")
    return found, main_data


def chunk_literal_checks(image: bytes, partitions: list[dict], script: bytes) -> list[dict]:
    checks = []
    for part in partitions:
        count = (part["payload_bytes"] + CHUNK - 1) // CHUNK
        matched = 0
        for index in range(count):
            begin = part["offset"] + 1024 + index * CHUNK
            length = min(CHUNK, part["payload_bytes"] - index * CHUNK)
            digest = hashlib.md5(image[begin:begin + length]).hexdigest().encode()
            matched += digest in script
        checks.append({"name": part["name"], "chunk_count": count,
                       "literals_matched": matched})
    return checks


def inspect(path: Path) -> dict:
    with path.open("rb") as stream:
        zip_sha256 = hashlib.file_digest(stream, "sha256").hexdigest()
    with zipfile.ZipFile(path) as archive:
        bad_member = archive.testzip()
        if bad_member:
            raise ValueError(f"ZIP CRC failed for {bad_member}")
        bins = [name for name in archive.namelist() if name.endswith("CUST_PIO.BIN")]
        md5_files = [name for name in archive.namelist() if name.endswith("CUST_PIO.md5")]
        if len(bins) != 1 or len(md5_files) != 1:
            raise ValueError("expected one CUST_PIO.BIN and one CUST_PIO.md5")
        image = archive.read(bins[0])
        companion = archive.read(md5_files[0]).decode("ascii").strip()
    if image[:6] != b"GEMINI" or struct.unpack_from("<I", image, 6)[0] != len(image):
        raise ValueError("Gemini header or declared size invalid")
    image_md5 = hashlib.md5(image).digest()
    salted = hashlib.md5((SALT + qt5_text_from_digest(image_md5)).encode()).hexdigest()
    body_stored = image[0xEA:0x10A].decode("ascii", "replace")
    body_match = hashlib.md5(image[0x400:]).hexdigest() == body_stored
    partitions = partition_checks(image)
    scripts, main_script = script_checks(image)
    chunks = chunk_literal_checks(image, partitions, main_script)
    spapp = next((part for part in chunks if part["name"] == "spapp2."), None)
    rootfs = next((part for part in chunks if part["name"] == "rootfs2."), None)
    if spapp is None or rootfs is None:
        raise ValueError("rootfs2 or spapp2 partition missing")
    result = {
        "official_zip_sha256": zip_sha256,
        "gemini_bytes": len(image),
        "gemini_sha256": hashlib.sha256(image).hexdigest(),
        "version": image[0x40:0x80].split(b"\0", 1)[0].decode("ascii", "replace"),
        "companion_salted_md5_match": companion == salted,
        "body_md5_match": body_match,
        "partition_count": len(partitions),
        "partition_md5_matches": sum(part["md5_match"] for part in partitions),
        "scripts": scripts,
        "chunk_count": sum(part["chunk_count"] for part in chunks),
        "chunk_literals_matched": sum(part["literals_matched"] for part in chunks),
        "rootfs_chunk_count": rootfs["chunk_count"],
        "rootfs_chunk_literals_matched": rootfs["literals_matched"],
        "spapp_chunk_count": spapp["chunk_count"],
        "spapp_chunk_literals_matched": spapp["literals_matched"],
    }
    result["modeled_stock_checks_match"] = (
        result["companion_salted_md5_match"] and body_match and
        result["partition_md5_matches"] == len(partitions) and
        all(script["header_crc_match"] and script["data_crc_match"] for script in scripts) and
        result["chunk_literals_matched"] == result["chunk_count"]
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("official_zips", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps([inspect(path) for path in args.official_zips], indent=2))


if __name__ == "__main__":
    main()
