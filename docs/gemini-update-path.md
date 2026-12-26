# Gemini update path across WS02 and WS05

This is a **read-only update-format result**, not a flashable package,
root proof on current firmware, or installer profile.

An [independent W3050NEX firmware project](https://github.com/TechIdiots-LLC/W3050NEX-firmware/tree/783b8df57c446191b035fa09d70c416f9eb23dd4)
reports that a modified `PIO_WS02_1.1.08` Gemini application image passed
the update checks and booted on a DMH-W3050NEX. Its repository documents
the container's external salted MD5, body MD5, partition MD5s, update
script uImage CRCs and application-chunk literals. That physical result
belongs to their model and build; their repository ships no Pioneer image.

We independently applied those **stock-package checks** to official
Pioneer updates already held for four models across two image families. The
[read-only verifier](../experimental/verify_gemini_update.py) reports:

```sh
python3 experimental/verify_gemini_update.py OFFICIAL_UPDATE.zip
```

| Exact official update | External salted MD5 | Body / partitions | Script CRCs | `spapp2` literals |
| --- | --- | --- | --- | --- |
| DMH-A5650BT `PIO_WS02_1.0.08` | match | match / 17 of 17 | 2 of 2 match | 37 of 37 |
| DMH-A5650BT `PIO_WS02_1.1.00` | match | match / 17 of 17 | 2 of 2 match | 37 of 37 |
| SPH-DA77DAB `PIO_WS02_1.0.08` | match | match / 17 of 17 | 2 of 2 match | 37 of 37 |
| DMH-AP6650BT `PIO_WS05_3.0.07` | match | match / 17 of 17 | 2 of 2 match | 34 of 34 |
| DMH-AP6650BT `PIO_WS05_3.1.16` | match | match / 17 of 17 | 2 of 2 match | 34 of 34 |
| SPH-PF97BT `PIO_WS05_3.0.07` | match | match / 17 of 17 | 2 of 2 match | 34 of 34 |
| SPH-PF97BT `PIO_WS05_3.1.16` | match | match / 17 of 17 | 2 of 2 match | 34 of 34 |

The external check uses `md5("Techwinsz#*0825" +
QString::fromUtf8(raw_md5(CUST_PIO.BIN)))`; its raw-digest-to-UTF-8
step matters. Python's ordinary replacement decoder produces a different
value for the official AP6650BT 3.1.16 image, while the Qt5-compatible
decoder reproduces its stock `CUST_PIO.md5` exactly. The body digest
matches `md5(CUST_PIO.BIN[0x400:])`. Every measured partition-table MD5
matches its payload after the 1024-byte sub-header. Both identified
script uImages have matching header and data CRC32 values, and all
measured `spapp2` chunk digests occur in the main update script. The
extended verifier finds **85 of 85** partition-chunk literals across
all measured nonempty partitions in every package, including `rootfs2`
and `spsdk2`.
[Exact ZIP and image SHA-256 values](../evidence/gemini-update-checks.json).

A one-bit offline change in the A5650BT 1.1.00 `spapp2` payload was
detected: the external and body hashes failed, the partition matches
fell to 16/17, and script-literal matches to 84/85 (including 36/37
for `spapp2`). The two script CRCs remained valid because the scripts
were untouched. No modified
package was retained or installed.

This shows that the **modeled checks and layout are shared** by these
exact WS02 and WS05 stock builds. It does not prove that a modified
image for any of these four models is accepted on hardware, that its runtime
will boot arbitrary changes, or that update access yields UID 0 there.
The older wireless CarPlay entry was rejected by the newer A5650BT
1.1.00 and AP6650BT 3.1.16 plugins; this update path has separate
evidence gates below.

## Current builds: update-derived ARM boot markers

The [offline-only proof tool](../experimental/gemini_update_boot_probe.py)
has three **exact ZIP hash-pinned profiles**: A5650BT `1.1.00`, AP6650BT
`3.1.16`, and PF97BT `3.1.16`. Each profile adds one harmless UID
marker to `rootfs2:/etc/init.d/rcS` in a private copy, rebuilds
SquashFS, updates the `rootfs2` partition MD5 and two script chunk
literals, recalculates the script CRCs, body MD5 and external salted
MD5, then verifies the resulting update. **All 17 partition MD5s and
85 chunk literals match**, along with both script CRCs and the other
modeled checks. The modified update is deleted after the test.

The tool extracts `rootfs2` **back from the rebuilt update** and boots
it with stock BusyBox init under a generic ARM/QEMU kernel. The
modified `rcS` writes and prints a model-specific `*_UPDATE_GUEST_UID=0`
marker; an untouched stock rootfs runs the same guest without that
marker. A5650BT was reproduced after moving to the shared tool;
AP6650BT and PF97BT each produced two matching runs. Curated proofs:
[A5650BT](../evidence/a5650-update-boot.json),
[AP6650BT](../evidence/ap6650-update-boot.json),
[PF97BT](../evidence/pf97-update-boot.json).

```sh
python3 experimental/gemini_update_boot_probe.py \
  --profile a5650-ws02-1.1.00 --official-zip OFFICIAL_A5650_1_1_00.zip \
  --kernel MATCHING_ARM_KERNEL --stock-log stock.log \
  --modified-log modified.log --result result.json
```

Use `--profile ap6650-ws05-3.1.16` or `pf97-ws05-3.1.16` only with its
own official ZIP. A wrong-model ZIP fails the hash gate before a private
image is built.

This proves **UID-0 script execution from update-derived bytes in a
generic ARM guest** for those three exact packages. It does not prove
that their receivers accept modified packages, secure boot behavior on
hardware, physical root, or persistence. The guest does not emulate the
full Sunplus/eCos receiver. No modified firmware or flashable artifact
is published.

Before adding an installer profile, each model still needs its own
update-side write and recovery analysis, plus physical installation
and rollback proof. Other model packages still need modified-image
ARM and hardware gates. Shared checksums alone are not permission to
cross-flash.
