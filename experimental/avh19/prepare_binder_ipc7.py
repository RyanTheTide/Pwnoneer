#!/usr/bin/env python3
"""Prepare upstream Linux 6.1 Binder sources for guest-only IPC protocol 7."""

import argparse
import hashlib
import urllib.request
from pathlib import Path

BASE = "https://raw.githubusercontent.com/gregkh/linux/v6.1.176/drivers/android/"
SOURCES = {
    "binder.c": "27528c0d42035c8f0445c9da3614bdb1d773c33fb4e3dd14a670cd2cdcedee73",
    "binder_alloc.c": "fe626448c27165f8fcb63b8d44cb2bdffd49529ba1c09ef073ac5a72bd218b64",
    "binder_alloc.h": "cd1620c847e6c0e67694f205f7476334249404a7340608bb3a05d544bba87726",
    "binder_internal.h": "060c66e39ea65e39804d1a42a607e49176a1dbc5041c0d7bef84db7d12fdb9a5",
    "binder_trace.h": "ac51e7f131156a28ddee67a860be29b147383af5c1798201ee44a6b834323d0d",
}
MAKEFILE = b"obj-m := binder_linux.o\nbinder_linux-y := binder.o binder_alloc.o\nccflags-y += -I$(src) -DBINDER_IPC_32BIT\n"
OLD = b"module_param_named(debug_mask, binder_alloc_debug_mask,"
NEW = b"module_param_named(alloc_debug_mask, binder_alloc_debug_mask,"


def prepare(output):
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"refusing to replace files in {output}")
    data = {}
    for name, expected in SOURCES.items():
        with urllib.request.urlopen(BASE + name, timeout=25) as response:
            content = response.read()
        if hashlib.sha256(content).hexdigest() != expected:
            raise ValueError(f"upstream source hash changed: {name}")
        data[name] = content
    if data["binder_alloc.c"].count(OLD) != 1:
        raise ValueError("allocator module parameter pattern changed")
    data["binder_alloc.c"] = data["binder_alloc.c"].replace(OLD, NEW)
    output.mkdir(parents=True, exist_ok=True)
    for name, content in data.items():
        (output / name).write_bytes(content)
    (output / "Makefile").write_bytes(MAKEFILE)
    print("prepared", output, "patched_allocator_sha256",
          hashlib.sha256(data["binder_alloc.c"]).hexdigest())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output_dir", type=Path)
    args = p.parse_args()
    prepare(args.output_dir)


if __name__ == "__main__":
    main()
