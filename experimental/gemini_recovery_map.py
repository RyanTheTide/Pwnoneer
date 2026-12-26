#!/usr/bin/env python3
"""Inventory exact Gemini update write targets and packaged U-Boot clues.

Read-only. A packaged uboot2 string is a lead, not proof that an installed
first-stage bootloader can recover a failed update.
"""

import argparse
import hashlib
import json
import re
import struct
import subprocess
import tempfile
import zipfile
from pathlib import Path

if __package__:
    from .verify_gemini_update import partition_checks, script_checks
else:
    from verify_gemini_update import partition_checks, script_checks


def selector_references(uboot_image: bytes) -> dict:
    if uboot_image[:4] != bytes.fromhex("27051956") or uboot_image[31] != 0:
        raise ValueError("uboot2 is not an uncompressed ARM uImage")
    payload_size = struct.unpack_from(">I", uboot_image, 12)[0]
    load_address = struct.unpack_from(">I", uboot_image, 16)[0]
    payload = uboot_image[64:64 + payload_size]
    if len(payload) != payload_size:
        raise ValueError("short uboot2 payload")
    name_offset = uboot_image.find(b"ota_uboot12\0")
    if name_offset < 64:
        raise ValueError("selector variable name missing")
    name_address = load_address + name_offset - 64
    pointer = struct.pack("<I", name_address)
    literal_addresses = set()
    index = 0
    while True:
        index = uboot_image.find(pointer, index)
        if index < 0:
            break
        literal_addresses.add(load_address + index - 64)
        index += 1
    with tempfile.TemporaryDirectory(prefix="gemini-uboot-map-") as directory:
        binary = Path(directory) / "uboot.bin"
        binary.write_bytes(payload)
        listing = subprocess.run(
            ["objdump", "-D", "-b", "binary", "-m", "arm", "-EL",
             f"--adjust-vma={hex(load_address)}", str(binary)],
            check=True, capture_output=True, text=True).stdout.splitlines()
    calls = []
    for line_no, line in enumerate(listing):
        target = re.search(r"@ 0x([0-9a-f]+)", line)
        if not target or int(target.group(1), 16) not in literal_addresses:
            continue
        if not re.search(r"\bldr\s+r0,", line):
            continue
        site = re.match(r"\s*([0-9a-f]+):", line)
        following = next((re.search(r"\bbl\s+(0x[0-9a-f]+)", item)
                          for item in listing[line_no + 1:line_no + 25]
                          if re.search(r"\bbl\s+0x", item)), None)
        if site and following:
            calls.append({"load_site": "0x" + site.group(1),
                          "literal_address": hex(int(target.group(1), 16)),
                          "first_call_target": following.group(1)})
    all_literals_referenced = {int(entry["literal_address"], 16)
                               for entry in calls} == literal_addresses
    return {
        "uboot_load_address": hex(load_address),
        "selector_name_address": hex(name_address),
        "selector_literal_count": len(literal_addresses),
        "selector_xref_count": len(calls),
        "all_literals_referenced": all_literals_referenced,
        "first_call_targets": sorted({entry["first_call_target"] for entry in calls}),
        "all_identified_xrefs_call_f19308": (
            all_literals_referenced and
            {entry["first_call_target"] for entry in calls} == {"0xf19308"}),
        "f19308_calls_f19290": any(
            re.search(r"^\s*f19310:.*\bbl\s+0xf19290\b", line)
            for line in listing),
    }


def inspect(path: Path) -> dict:
    with path.open("rb") as stream:
        zip_sha256 = hashlib.file_digest(stream, "sha256").hexdigest()
    with zipfile.ZipFile(path) as archive:
        members = [name for name in archive.namelist() if name.endswith("CUST_PIO.BIN")]
        if len(members) != 1:
            raise ValueError("expected exactly one CUST_PIO.BIN")
        image = archive.read(members[0])
    if image[:6] != b"GEMINI":
        raise ValueError("not a Gemini image")
    partitions = partition_checks(image)
    scripts, _ = script_checks(image)
    main = next(item for item in scripts if item["name"] == "main update script")
    script = image[main["offset"] + 64:main["offset"] + 64 + main["payload_bytes"]]
    lines = script.decode("latin1").splitlines()
    targets = {
        "erase": re.findall(r"^\s*nand erase\.part\s+(\S+)", "\n".join(lines), re.M),
        "write": re.findall(r"^\s*nand write\s+\S+\s+(\S+)", "\n".join(lines), re.M),
        "readback": re.findall(r"^\s*nand read\s+\S+\s+(\S+)", "\n".join(lines), re.M),
    }
    uboot = next((entry for entry in partitions if entry["name"] == "uboot2"), None)
    if not uboot:
        raise ValueError("uboot2 partition missing")
    start = uboot["offset"] + 1024
    data = image[start:start + uboot["payload_bytes"]]
    result = {
        "official_zip_sha256": zip_sha256,
        "gemini_sha256": hashlib.sha256(image).hexdigest(),
        "version": image[0x40:0x80].split(b"\0", 1)[0].decode("ascii", "replace"),
        "main_script_sha256": hashlib.sha256(script).hexdigest(),
        "erase_targets": targets["erase"],
        "erase_count": len(targets["erase"]),
        "write_command_count": len(targets["write"]),
        "readback_command_count": len(targets["readback"]),
        "literal_write_targets": sorted({name for name in targets["write"] if not name.startswith("$")}),
        "nvm_erase_or_write_literal": any(name == "nvm" for name in targets["erase"] + targets["write"]),
        "uboot0a_erase_or_write_literal": any(name == "uboot0a" for name in targets["erase"] + targets["write"]),
        "selector_setenv_in_script": any(re.search(r"\bsetenv\s+ota_uboot12\b", line) for line in lines),
        "saveenv_in_script": any(re.search(r"\bsaveenv\b", line) for line in lines),
        "partition_layout_guard": "printenv part_sizes" in script.decode("latin1"),
        "uboot2_sha256": hashlib.sha256(data).hexdigest(),
        "uboot2_string_counts": {token.decode(): data.count(token) for token in (
            b"ota_uboot12", b"isp_retry_cnt", b"ISPBOOOT.BIN", b"bootdelaykey")},
        "selector_reference_trace": selector_references(data),
    }
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("official_zips", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps([inspect(path) for path in args.official_zips], indent=2))


if __name__ == "__main__":
    main()
