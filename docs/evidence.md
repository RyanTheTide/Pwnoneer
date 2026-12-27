# Evidence and boundaries

This is a curated public record. The full working directory contains
proprietary firmware extracts, guest images, NAND backups, and device logs;
those are not copied into this release repository. The small redacted
records under [`evidence/`](../evidence/) are included so the main claims
have concrete outputs rather than just a story.

| Claim | Evidence in this repo | Boundary |
| --- | --- | --- |
| Official firmware references | [Pioneer India update](https://pioneer-india.in/download-center/335/dmh-a5450bt-firmware-update/) and [Pioneer Brazil update page](https://pioneer.com.br/downloads/) | Regional packages were analyzed offline, not installed cross-region. |
| Cross-region CarPlay binary match | [Installed AU hash readback](../evidence/au-root-readback.txt) | `apple_carplay_server` SHA-256 `fd5d0ff325ae44184c9228cabe600f8dcbc0218fd9eb09098359341e01b52e09`; `libcarplay_plugin.so` SHA-256 `9927b75e7b48d6a424d59246e25f26b977814320ca06b90ed0d1c419aece605a`. These matched Indian and Brazilian extracts. |
| Owner language observation | Owner report for both DMH-A5450BT units | Both initially show Spanish and require the owner to select English. This is consistent with a shared regional default or saved setting, but does not identify the installed firmware region. The binary hashes above provide the stronger cross-region comparison. |
| Image-format CVEs | [Qt's original advisory](https://lists.qt-project.org/pipermail/announce/2015-April/000067.html) | BMP/ICO/GIF issues are known 2015 CVEs. Our media tests do not establish hardware RCE. |
| CarPlay overflow lead | [Apple's advisory](https://support.apple.com/en-euro/122403) and [public crash PoC](https://github.com/TheGamingGallifreyan/LiberationPlay-CVE-2025-24132-AirBourne-POC) | Apple's CVE description covers a local-network crash. The root continuation here was established separately for this old binary. |
| Full modeled guest chain | [QEMU USB-stage result](../evidence/qemu-usb-stage.json) | Stock reference server/plugin with explicit guest Sunplus product-check and MFi models. Virtual FAT32 and guest IP, not physical hardware. |
| Installed AU root | [Redacted root shell result](../evidence/au-root-shell.json) and [USB readback](../evidence/au-root-readback.txt) | Physical root from CarPlay plus USB stage. This console was temporary and did not alter firmware partitions. |
| Spare cold-boot root | [USB-free cold-boot readback](../evidence/spare-coldboot-no-usb.txt) | Password-gated port 23 returned after full power cut; `id` returned UID 0; NVM wrapper and stock companion hashes match. |
| Installed AU end-to-end run | [Curated install and dump result](../evidence/installed-au-end-to-end-2026-12-26.json) | Fresh-stock install and cold-boot login passed. The owner separately reports a USB-free cold boot before the dump; that specific power cycle was not captured in the installer log. |
| A5650BT WS02 offline work | [Curated version matrix](../evidence/a5650-offline.json) and [research note](a5650-offline.md) | 1.0.07/1.0.08 QEMU UID-0 command and two-boot GOC wrapper; no physical A5650BT root/persistence. 1.1.00 rejects this oversized-key path. |
| AP6650BT WS05 offline work | [Curated version matrix](../evidence/ap6650-offline.json) and [research note](ap6650-offline.md) | 3.0.07 QEMU UID-0 command and two-boot GOC wrapper; no physical AP6650BT root/persistence. 3.1.16 rejects the same key path. |

On both owner units, 25 logical NAND images plus 25 images with out-of-band
data were independently checked against receiver-generated SHA-256 and
size manifests. Each acquisition totaled **553,648,128 bytes**. The raw
images are private because `nvm` and `userdata` can contain keys, contacts,
pairing data, and settings. The release contains no NAND image, original
Pioneer driver, update package, MFi certificate, password, or device token.

For the packaged dump demo, the verifier first rechecked the private spare
backup. On the installed unit the packaged receiver script then completed
both `nanddump` passes to USB and wrote `DUMP_COMPLETE`; the same verifier
checked all 50 new images and 553,648,128 bytes. Its host console dropped
near the end, so the original `--dump` process returned an error even
though the receiver completed the dump. The polling reconnect path is
fixed in the release candidate and has not yet been exercised live.

The release wrapper is the self-authored `wrapper.so` inside
[`persistence.tar.gz`](../persistence.tar.gz), SHA-256
`39944f0460c9bbbdd11c364f7d9b0d4cc5086fdfc1f338f1b654744d5cfb10a0`.
Its C source is in [`bundle/wrapper.c`](../bundle/wrapper.c). It calls the
unchanged stock driver from NVM and starts a password-gated console on the
receiver's own hotspot. The [release installer](../install.py) is pinned to
the exact stock driver and service hashes. The corrected fresh-stock
installer completed on the installed Australian unit; the active driver
and stock companion hashes were also read back in the post-install dump.
