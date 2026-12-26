# Gemini update path across WS02 and WS05

This records read-only stock-format checks and **offline ARM boot
proofs**. It is not a physical root result or installer profile.

An [independent W3050NEX firmware project](https://github.com/TechIdiots-LLC/W3050NEX-firmware/tree/783b8df57c446191b035fa09d70c416f9eb23dd4)
reports that a modified `PIO_WS02_1.1.08` Gemini application image passed
the update checks and booted on a DMH-W3050NEX. Its repository documents
the container's external salted MD5, body MD5, partition MD5s, update
script uImage CRCs and application-chunk literals. That physical result
belongs to their model and build; their repository ships no Pioneer image.

We independently applied those **stock-package checks** to official
Pioneer updates now held for six models across two image families. The
[read-only verifier](../experimental/verify_gemini_update.py) reports:

```sh
python3 experimental/verify_gemini_update.py OFFICIAL_UPDATE.zip
```

| Exact official update | External salted MD5 | Body / partitions | Script CRCs | `spapp2` literals |
| --- | --- | --- | --- | --- |
| DMH-A5650BT `PIO_WS02_1.0.08` | match | match / 17 of 17 | 2 of 2 match | 37 of 37 |
| DMH-A5650BT `PIO_WS02_1.1.00` | match | match / 17 of 17 | 2 of 2 match | 37 of 37 |
| SPH-DA77DAB `PIO_WS02_1.0.08` | match | match / 17 of 17 | 2 of 2 match | 37 of 37 |
| SPH-DA77DAB `PIO_WS02_1.1.08` | match | match / 17 of 17 | 2 of 2 match | 37 of 37 |
| DMH-W3000NEX `PIO_WS02_1.1.08` | match | match / 17 of 17 | 2 of 2 match | 37 of 37 |
| DMH-W3050NEX `PIO_WS02_1.1.08` | match | match / 17 of 17 | 2 of 2 match | 37 of 37 |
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
[Earlier ZIP and image SHA-256 values](../evidence/gemini-update-checks.json)
and [current US WS02 checks](../evidence/ws02-us-1108-exact.json).

A one-bit offline change in the A5650BT 1.1.00 `spapp2` payload was
detected: the external and body hashes failed, the partition matches
fell to 16/17, and script-literal matches to 84/85 (including 36/37
for `spapp2`). The two script CRCs remained valid because the scripts
were untouched. No modified package was retained or installed.

This shows that the **modeled checks and layout are shared** by these
exact WS02 and WS05 stock builds. It does not prove that a modified
image for any of these six models is accepted on hardware, that its runtime
will boot arbitrary changes, or that update access yields UID 0 there.
The older wireless CarPlay entry was rejected by the newer A5650BT
1.1.00 and AP6650BT 3.1.16 plugins; this update path has separate
evidence gates below.

## Current builds: update-derived ARM boot markers

The [offline-only proof tool](../experimental/gemini_update_boot_probe.py)
has six **exact ZIP hash-pinned profiles**: A5650BT `1.1.00`, DA77DAB,
W3000NEX and W3050NEX `1.1.08`, and AP6650BT and PF97BT `3.1.16`.
Each profile adds one harmless UID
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
DA77DAB, AP6650BT and PF97BT each produced two matching runs; each US
1.1.08 ZIP passed its own stock/modified guest pair. Curated proofs:
[A5650BT](../evidence/a5650-update-boot.json),
[DA77DAB](../evidence/da77-1108-update-boot.json),
[W3000NEX and W3050NEX](../evidence/ws02-us-1108-exact.json),
[AP6650BT](../evidence/ap6650-update-boot.json),
[PF97BT](../evidence/pf97-update-boot.json).

```sh
python3 experimental/gemini_update_boot_probe.py \
  --profile a5650-ws02-1.1.00 --official-zip OFFICIAL_A5650_1_1_00.zip \
  --kernel MATCHING_ARM_KERNEL --stock-log stock.log \
  --modified-log modified.log --result result.json
```

Use `--profile da77-ws02-1.1.08`, `w3000-ws02-1.1.08`,
`w3050-ws02-1.1.08`, `ap6650-ws05-3.1.16` or `pf97-ws05-3.1.16`
only with its own official ZIP. A wrong-model ZIP
fails the hash gate before a private image is built. DA77DAB needed
the tool's second deterministic SquashFS timestamp: its first attempt
produced a NUL in the whole-image MD5, which the stock Qt string path
cannot safely pass through.

This proves **UID-0 script execution from update-derived bytes in a
generic ARM guest** for those six exact packages. It does not prove
that their receivers accept modified packages, secure boot behavior on
hardware, physical root, or persistence. The guest does not emulate the
full Sunplus/eCos receiver. No modified firmware or flashable artifact
is published.

Before adding an installer profile, each model still needs its own
update-side write and recovery analysis, plus physical installation
and rollback proof. Other model packages still need independent ARM
and hardware gates. Shared checksums alone are not permission to
cross-flash.

## What the exact update scripts write

The [read-only recovery mapper](../experimental/gemini_recovery_map.py)
checked the exact A5650BT 1.1.00, DA77DAB 1.1.08, AP6650BT 3.1.16 and PF97BT 3.1.16
packages. Each main script names 17 side-2 `nand erase.part` targets and
has 85 write plus 85 readback commands. There is no literal erase or
write target named `nvm` or `uboot0a`, and no `setenv ota_uboot12` or
`saveenv` command in those scripts. The `nvm_48M` text occurs in a
`part_sizes` layout check, not a write command.

Each **packaged `uboot2`** contains the strings `ota_uboot12`,
`isp_retry_cnt`, `ISPBOOOT.BIN` and `bootdelaykey`. Those strings give
concrete code locations to inspect for A/B selection and recovery, but
they do not establish the behavior of the installed first-stage
`uboot0a`, which is not in the update package. The independent
[W3050NEX recovery work](https://github.com/TechIdiots-LLC/W3050NEX-firmware/tree/783b8df57c446191b035fa09d70c416f9eb23dd4)
measured A/B recovery on its own hardware; that result cannot be
transferred to these four models without readback and a safe physical
test. [Exact script and `uboot2` hashes](../evidence/gemini-recovery-map.json).
The W3000NEX and W3050NEX 1.1.08 ZIPs contain the exact DA77DAB
Gemini bytes, so their packaged scripts and `uboot2` content match
DA77DAB. Installed first-stage state and physical A/B behavior remain
independent questions for each receiver.

The mapper also disassembles the packaged ARM `uboot2` image. For each
of these four exact packages, it found 16 literal pointers to the
`ota_uboot12` variable name and 17 `ldr r0` references to those
pointers. The first branch-with-link after each reference targets
`0xf19308`, a helper that calls `0xf19290` and returns a default when
the name is absent. That is consistent with **reading** the selector;
it is not proof there is no other write path, nor proof that the
installed first-stage uses this packaged `uboot2` code.
