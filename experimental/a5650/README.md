# A5650BT hard-float marker wrapper — offline artifact

`wrapper-marker.so` is the self-authored, 1,120,764-byte ARM hard-float
wrapper used in the [two-boot 1.0.08 QEMU test](../../docs/a5650-offline.md).
SHA-256:
`b66d5b0c42ed854b845e7e95e732e5a3a5ad7f7bf3f9a9e3955fc937a77157e0`.
It was built from [`bundle/wrapper.c`](../../bundle/wrapper.c) with
`PERSISTENT_APPEND` defined, then padded to the size of the separately
extracted stock GOC driver. **The stock driver is not included.** This
wrapper only writes a marker and forwards exports; it does not start the
password-protected console.

This is a reproducibility artifact, **not a hardware installer**. The
owner's A5650BT NVM file, YAFFS2 behavior, Bluetooth function, physical
boot, and restoration path remain unverified. The released USB installer
is pinned to the A5450BT WS01 and will reject this WS02 unit.
