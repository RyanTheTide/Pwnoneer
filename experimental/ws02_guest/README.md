# W3000NEX 1.0.05 isolated ARM guest

This is a loopback-only reproduction of the
[archived W3000NEX result](../../docs/w3000-1005-offline.md). It reads an
owner-supplied stock ZIP with SHA-256
`123359a9043064304b977096a26b0ac589acba9174b6526ccb74e189b66255c7`.
No vendor firmware or built guest image belongs in this repository.

## Prerequisites

- Python 3 with `cryptography`, `unsquashfs`, `qemu-system-arm`, and an
  `arm-linux-gnueabihf-gcc` cross compiler.
- The ARM `vmlinuz-6.1.0-50-armmp` and `e1000.ko` from Debian armhf
  `linux-image-6.1.0-50-armmp` version `6.1.176-1`. Their expected SHA-256
  values are `1ae18b60e4720ef744afac6fb51d18a1cd377521072dab55772c2fc09ed290d4`
  and `426767257f259dbfcb9eab717881719d64b6c3fd2052118feb79100a667e0c0f`.
  The downloaded `.deb` in the recorded run had SHA-256
  `ddd1d8dd0c6beabb9eb96bcfab26549eb30c63331bae31de481ffae4af0e982a`.
- A matching guest-only 32-bit Binder module for that kernel. The recorded
  module has SHA-256
  `f4ffc3dd6d769a86160da9838d6491f6efe327c22ffc9f7ba044a826db5b3115`.
  It was built out of tree from Linux `v6.1.176` `drivers/android`
  `binder.c`, `binder_alloc.c` and their local headers, with
  `ccflags-y += -DBINDER_IPC_32BIT`. The combined module renamed the
  allocator's `module_param_named(debug_mask, ...)` to
  `module_param_named(alloc_debug_mask, ...)` to avoid a duplicate
  parameter. Use the same Debian kernel headers. If your independent
  build differs in hash, `--allow-binder-rebuild` allows a guest test and
  records the difference. The pinned module is the exact evidence input.

For a local module rebuild, copy those five files from the
[Linux v6.1.176 Android driver tree](https://github.com/gregkh/linux/tree/v6.1.176/drivers/android),
make the parameter rename above, and use this out-of-tree Makefile with
matching Debian headers and an ARM cross compiler:

```make
obj-m := binder_linux.o
binder_linux-y := binder.o binder_alloc.o
ccflags-y += -I$(src) -DBINDER_IPC_32BIT
```

```sh
make -C /path/to/linux-headers-6.1.0-50-armmp \
  M="$PWD" ARCH=arm CROSS_COMPILE=arm-linux-gnueabihf- modules
```

## Build and run

Place the ZIP, module files and outputs **outside** this repository.
The examples below use paths you supply:

```sh
python3 experimental/ws02_guest/build_shims.py \
  --cc /path/to/arm-linux-gnueabihf-gcc \
  --output-dir /path/to/private/shims
python3 experimental/ws02_guest/build_guest.py \
  /path/to/DMH-W3000NEX.zip \
  --binder-module /path/to/binder_linux.ko \
  --e1000-module /path/to/e1000.ko \
  --shims /path/to/private/shims \
  --output /path/to/private/w3000-guest.cpio.gz
python3 experimental/ws02_guest/run_guest.py auth \
  --kernel /path/to/vmlinuz-6.1.0-50-armmp \
  --initrd /path/to/private/w3000-guest.cpio.gz \
  --output /path/to/private/auth.json
python3 experimental/ws02_guest/run_guest.py setup16 \
  --kernel /path/to/vmlinuz-6.1.0-50-armmp \
  --initrd /path/to/private/w3000-guest.cpio.gz \
  --output /path/to/private/setup16.json
python3 experimental/ws02_guest/run_guest.py uid0 \
  --kernel /path/to/vmlinuz-6.1.0-50-armmp \
  --initrd /path/to/private/w3000-guest.cpio.gz \
  --output /path/to/private/uid0.json
```

The normal control should report auth and SETUP `200`; the last result
should report `"uid0_marker": true`. The serial log next to each JSON
contains the guest's detailed trace. Repeated runs can produce different
encrypted-key and serial-log hashes because guest state and timing vary.
The shared guest script still emits `A5650_*` labels; the builder pins
and extracts **W3000NEX 1.0.05** stock rootfs, SDK and app bytes.

The QEMU network uses `restrict=on` and only forwards
`127.0.0.1:27082` to guest port 7000. The MFi, Sunplus MMIO and startup
models run inside the disposable guest. This proves no behavior on a
physical W3000NEX and supplies no installer profile.
