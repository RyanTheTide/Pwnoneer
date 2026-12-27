# Platform support

Pwnoneer targets Pioneer wireless CarPlay receivers by exact firmware build.
The goal is an extracted ARM implementation and a reproducible isolated ARM
result for each widely available firmware family, followed by separate
physical validation for each installer profile. This inventory begins with
models sold by [Pioneer Australia](https://www.pioneer.com.au/shop/car/multimedia-receivers/wireless-receivers/dmh-z6350bt/)
and includes regional siblings where official update packages are available.

**Released** means an owner receiver passed install, cold boot and console
checks. **ARM proof** means a full extracted userspace ran in an isolated ARM
guest and reached a UID-0 marker; it does not authorize an install on a new
model. **ARM RTSP OPTIONS response** means the extracted stock DIO process
owned port 7000 and answered one harmless loopback request in an isolated
guest after explicitly listed synthetic inputs; it is not a phone handshake
or code-execution proof. **ARM network stack write** means a network
request changed a byte beyond a stock 16-byte stack output in an isolated
guest with synthetic MFi responses; it is not code execution or physical
validation. **ARM SETUP accepted** means stock AirPlay returned `200` to
normal auth and paired 16/17-byte SETUP controls under synthetic guest MFi
responses; it does not prove the network-time AES write. **ARM runtime loaded**
means a stock process and CarPlay library ran
in a guest without an entry proof. A live Binder name does not by itself
prove iAP2 client registration or a CarPlay listener. **Firmware grouped** means update bytes
match, but no executable entry has been proven. **Catalogued** means a model
is known, with no suitable package analysis yet.

| Model and exact firmware | Status | Evidence and next gate |
| --- | --- | --- |
| DMH-A5450BT `PIO_WS01_3.0.04` | **Released** | [Owner hardware result](evidence.md), [exact-build installer](a5450-install.md). |
| DMH-A5650BT `PIO_WS02_1.0.07/1.0.08` | **ARM proof** | [Extracted Gemini userspace and UID-0 guest result](a5650-offline.md). Physical ingress, storage and service checks remain. |
| [SPH-DA77DAB](https://www.pioneer.com.au/shop/car/multimedia-receivers/wireless-receivers/sph-da77dab/) `PIO_WS02_1.0.07/1.0.08` | **ARM proof by exact firmware identity** | Both [official 1.0.07](https://www.pioneer.com.au/wp-content/uploads/2025/01/SPH-DA77DAB-1.0.07.zip) and [1.0.08](https://www.pioneer.com.au/wp-content/uploads/2024/02/SPH-DA77DAB-1.0.08.zip) images are byte-identical to their A5650BT counterparts. No DA77 hardware run. |
| [SPH-DA77DAB](https://pioneer-car.eu/uk/sph-da77dab/sph-da77dab) `PIO_WS02_1.1.08` | **Offline update-derived UID-0 proof; prior wireless entry rejected** | [Official latest ZIP and independent ARM guest](da77-1108-offline.md): server/plugin match A5650BT 1.1.00, 16-byte SETUP works and 17-byte key is rejected. A hash-pinned private update runs a UID-0 rootfs marker in generic ARM/QEMU. No physical DA77 update proof. |
| DMH-AP6650BT `PIO_WS05_3.0.07` | **ARM proof** | [Extracted Gemini userspace and UID-0 guest result](ap6650-offline.md). Physical ingress, storage and service checks remain. |
| [SPH-PF97BT](https://pioneer-car.eu/sph-pf97bt/sph-pf97bt) `PIO_WS05_3.0.07` | **ARM proof by exact firmware identity** | Its [official package](https://pioneer03.s3.amazonaws.com/firmware/SPH-PF97BT_FW_Ver3007.zip) contains the byte-identical AP6650BT 3.0.07 image. No PF97 hardware run. |
| DMH-A5650BT `PIO_WS02_1.1.00` | **Offline update-derived UID-0 proof; prior wireless entry rejected** | The newer CarPlay plugin rejects the oversized key. A [private rebuilt Gemini update](gemini-update-path.md) passes modeled checks and its recarved rootfs executes a harmless UID-0 boot marker in generic ARM/QEMU. Physical update acceptance and persistence are unproven. |
| DMH-AP6650BT `PIO_WS05_3.1.16` | **Offline update-derived UID-0 proof; prior wireless entry rejected** | The newer CarPlay plugin rejects the oversized key. Its [private rebuilt Gemini update](gemini-update-path.md) passes modeled checks and its recarved rootfs executes a harmless UID-0 boot marker in generic ARM/QEMU. Physical update acceptance and persistence are unproven. |
| DMH-AP6650BT `3.1.00/3.1.12` | **Prior wireless entry rejected by plugin identity** | These packages have the same CarPlay plugin bytes as 3.1.16, but modified-update ARM and hardware gates were not run for them. |
| DMH-A5650BT regional `V1.105` | **Catalogued** | [Pioneer AsiaCentre lists this newer download](https://pioneercarentertainment.com/software-and-firmware/); its exact firmware bytes and ARM behavior have not been analyzed. |
| SPH-PF97BT `PIO_WS05_3.1.16` | **Offline update-derived UID-0 proof; prior wireless entry rejected** | Its [current official package](https://pioneer03.s3.amazonaws.com/firmware/SPH-PF97BT_FW_Ver3116.zip) contains the byte-identical AP6650BT 3.1.16 image. Its own [hash-pinned update profile](gemini-update-path.md) passes modeled checks and runs a UID-0 marker in generic ARM/QEMU. No physical PF97 update proof. |
| [AVH-Z9150BT](https://www.pioneer.com.au/shop/uncategorized/avh-z9150bt/) `1.08` | **ARM network stack write with synthetic MFi** | Its [exact AVH18 guest](avh18-offline.md) showed the [17-byte stack write](../evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json); a separate [160-byte control](../evidence/avh18-avic18-avic19-avic20-network-canary-guest.json) changed the canary and hit `__stack_chk_fail`. No real-chip, code-execution, UID-0 or hardware result. |
| [AVH-Z9100DAB](https://pioneer-car.eu/uk/avh-z9100dab/avh-z9100dab) / [AVH-Z9100BT](https://pioneer-car.eu/uk/avh-z9100bt/avh-z9100bt) European `1.08` | **ARM network stack write by exact package identity** | Pioneer's [instructions](https://pioneer-car.eu/uk/asset/software_and_firmware/FIRMWARE_ID_26975/5ca1d683a20ac018f262493a18b1173ce7f10440/update_instructions) name both; [all 23 AVH18 files](../evidence/avh18-cross-region.json) match the tested Z9150BT update. Its offline [stack write](../evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json) and [canary failure](../evidence/avh18-avic18-avic19-avic20-network-canary-guest.json) transfer to these bytes. No installed, real-chip or hardware proof. |
| [AVIC-Z910DAB](https://www.pioneer.com.au/shop/uncategorized/avic-z910dab/) / [AVIC-Z710DAB](https://www.pioneer.com.au/shop/uncategorized/avic-z710dab/) `1.06` | **ARM network stack write with synthetic MFi** | Pioneer's [instructions](https://www.pioneer.com.au/wp-content/uploads/2024/06/AVIC-Z710DAB-Firmware-Update-Instruction.pdf) specify the same AVIC18 update for both. Its exact guest showed a [17-byte stack write](../evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json) and [160-byte canary failure](../evidence/avh18-avic18-avic19-avic20-network-canary-guest.json). No real-chip, code-execution, UID-0 or hardware result. |
| [AVIC-Z920DAB](https://www.pioneer.com.au/shop/uncategorized/avic-z920dab/) / [AVIC-Z720DAB](https://www.pioneer.com.au/shop/uncategorized/avic-z720dab/) `1.07` | **ARM network stack write with synthetic MFi** | Pioneer's [instructions](https://www.pioneer.com.au/wp-content/uploads/2024/06/AVIC-Z720DAB-Firmware-Update-Instruction.pdf) specify the same AVIC19 update for both. Its exact guest showed a [17-byte stack write](../evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json) and [160-byte canary failure](../evidence/avh18-avic18-avic19-avic20-network-canary-guest.json). No real-chip, code-execution, UID-0 or hardware result. |
| [AVH-Z9200DAB](https://www.pioneer.com.au/shop/uncategorized/avh-z9200dab/) `1.07` | **ARM network stack write with synthetic MFi** | The [exact AVH19 image](avh19-offline.md) returned auth/SETUP `200`; a [GDB comparison](../evidence/avh19-network-aes-stack-write-guest.json) found the 17-byte request wrote one byte beyond a 16-byte stack output. A [bounded canary test](../evidence/avh19-network-canary-abort-guest.json) reached the stock `__stack_chk_fail` call and restarted DIOPlayer. No real-chip, code-execution, UID-0 or hardware result. |
| [AVH-Z9250BT](https://pioneercarentertainment.com/products/avh-z9250bt/) `1.07` | **ARM network stack write by exact package identity** | Its [official 1.07 package](https://pioneercarentertainment.com/wp-content/uploads/2025/01/Firmware-update-for-AVH-Z9250BT-Ver1.07.zip) has [all 23 AVH19 files identical](../evidence/avh19-cross-region.json) to the tested Z9200DAB update. The offline [stack write](../evidence/avh19-network-aes-stack-write-guest.json) and [canary failure](../evidence/avh19-network-canary-abort-guest.json) results transfer to these bytes; no Z9250 hardware, real-chip, code-execution or UID-0 result. |
| [AVIC-Z930DAB](https://www.pioneer.com.au/shop/car/multimedia-receivers/gps-navigation-receivers/avic-z930dab/) `1.06` | **ARM network stack write with synthetic MFi** | Its exact AVIC20 guest showed a [17-byte stack write](../evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json) and [160-byte canary failure](../evidence/avh18-avic18-avic19-avic20-network-canary-guest.json). No real-chip, code-execution, UID-0 or hardware result. |
| AVH-W4500NEX regional AVH19 | **Lineage candidate** | [Independent AVH19 tools](https://github.com/LennartF22/pioneer-firmware) list this model, but its exact firmware bytes have not been matched to the tested Z9200DAB image. |
| [AVIC-Z630BT](https://pioneer-car.eu/uk/avic-z630bt/avic-z630bt) European `1.06` | **ARM network stack write by exact package identity** | [All 35 European update members](../evidence/avic20-cross-region.json) match the tested Australian AVIC20 package; its synthetic guest [stack write](../evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json) and [canary failure](../evidence/avh18-avic18-avic19-avic20-network-canary-guest.json) transfer to these bytes. No installed, real-chip or hardware proof. |
| [AVIC-Z730DAB](https://pioneer-car.eu/uk/avic-z730dab/avic-z730dab) European `1.06` | **ARM network stack write by exact package identity** | Same [35-member package match](../evidence/avic20-cross-region.json), [stack write](../evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json) and [canary failure](../evidence/avh18-avic18-avic19-avic20-network-canary-guest.json). No installed, real-chip or hardware proof. |
| [AVIC-Z830DAB](https://pioneer-car.eu/uk/avic-z830dab/avic-z830dab) European `1.06` | **ARM network stack write by exact package identity** | Same [35-member package match](../evidence/avic20-cross-region.json), [stack write](../evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json) and [canary failure](../evidence/avh18-avic18-avic19-avic20-network-canary-guest.json). No installed, real-chip or hardware proof. |
| [AVIC-Z930DAB](https://pioneer-car.eu/uk/avic-z930dab/avic-z930dab) European `1.06` | **ARM network stack write by exact package identity** | Same [35-member package match](../evidence/avic20-cross-region.json), [stack write](../evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json) and [canary failure](../evidence/avh18-avic18-avic19-avic20-network-canary-guest.json). No installed, real-chip or hardware proof. Camper variants are excluded from all four rows. |
| DMH-Z6350BT / DMH-ZF9350BT / SPH-EVO64DAB / SPH-EVO93DAB `3.09` | **Firmware grouped** | [Identical `20MD` payload after each model header](z-series.md). No extracted ARM executable yet. |
| DMH-Z6350BT `3.05` | **Firmware grouped across regions** | [Official India program and complete Australian `CS` OTA](../evidence/z6350-305-cross-region.json) match archived WT7600NEX 3.05 from `0x200` onward. This is a shared-program lead, not proof that the WT7600NEX update-signing vulnerability applies to Z6350BT. No decrypted ARM executable or installer proof. |
| SPH-EVO93DAB `3.08` | **Firmware identified** | [Earlier `20MD` payload](z-series.md) differs from the 3.09 group. No extracted ARM executable yet. |
| DMH-Z6350BT `3.00` | **Firmware identified** | [Older European `20MD` image](z-series.md) is also opaque; no raw ARM executable was found. |
| DMH-Z6350BT / DMH-WT7600NEX `2.01` | **Firmware grouped** | [Complete cross-region comparison](../evidence/wt7600-z6350-201-cross-region.json) shows byte-identical `20MD` program bytes from `0x200` onward, with model-specific headers. Neither update yields a raw ARM executable or a decryption key. |
| DMH-WT7600NEX `1.31` | **Firmware prefix identified** | [First 64 KiB](../evidence/wt7600-131-prefix.json) of an archived package already contains `20MD`. Full ZIP CRC, complete program identity and ARM behavior remain unchecked. |
| DMH-Z6350BT `1.13` | **Firmware identified** | [2020 Indian `20MD` image](z-series.md) is opaque too; no valid raw ARM executable was found. |
| DMH-ZF7650BT / SPH-EVO98DAB / SPH-EVO107DAB `3.02` | **Firmware grouped** | [Identical `24MD` program payload](z-series.md); system payloads differ. No extracted ARM executable yet. |
| DMH-ZF7650BT / DMH-ZF9650BT XNES India `1.03` | **Firmware identified** | [Pioneer's direct PRG update and procedure](../evidence/zf7650-9650-103-prg.json) name both models. The 230 MB file has no plaintext `24MD` header or raw ARM executable marker. No cross-region or installer proof. |
| DMH-ZF7650BT XNES India `1.0403` | **Firmware identified** | [Manufacturer-linked direct AVH](../evidence/zf7650-10403-direct-avh.json) passed ZIP CRC and contains one `24MD` program, distinct from the later measured 2.00/3.00/3.02 payloads. No extracted executable or ARM entry. |
| SPH-EVO98DAB / SPH-EVO107DAB `1.70` | **Firmware grouped** | [Older official `24MD` programs](../evidence/z24md-evo-170.json) match exactly from offset `0x200`; model header blocks differ. [Conventional common RSA-signature checks](../evidence/md-evo170-rsa-hypotheses.json) were negative. This group differs from 3.02 and yields no ARM executable yet. |
| SPH-EVO98DAB / SPH-EVO107DAB / SPH-DA97DAB `2.00` | **Firmware grouped** | [Three official European packages](../evidence/evo-24md-200-300-packages.json) have byte-identical `24MD` program payloads from `0x200` onward. This version differs from 1.70, 3.00 and 3.02. No extracted ARM executable yet. |
| [DMH-ZF8550BT](https://www.pioneer.com.au/shop/uncategorized/dmh-zf8550bt/) `2.00` | **Firmware grouped** | Its `23MD`/`KB045/XNGS` program matches [WT3800NEX 2.00 from `0x200` onward](../evidence/ota-20md-23md-families.json). No extracted ARM executable yet. |
| DMH-ZF7650BT / DMH-ZF8750BT / DMH-ZF9650BT / SPH-DA97DAB / SPH-EVO107DAB / SPH-EVO98DAB `3.00` | **Firmware grouped** | [Identical `24MD` program payload](z-series.md) across three official Latin American packages and three European packages. [EVO107DAB](../evidence/evo107-300-24md.json) and [EVO98DAB](../evidence/evo-24md-200-300-packages.json) exact-package evidence. No extracted ARM executable yet. |
| [SPH-EVO109DAB](https://pioneer-car.eu/sph-evo109dab/sph-evo109dab) `1.03` | **Firmware identified** | [Distinct `KB122/XNEU` `24MD` update](z-series.md) with a 289 MB program. No extracted ARM executable yet. |
| [DMH-SF900 / DMH-SF600](https://jpn.pioneer/ja/car/dl/dmh-sf900_sf600/) Japan `3.02` | **Catalogued lineage lead** | Pioneer lists model-specific `.avh` updates; `DMH-SF900` also appears in the separately measured ZF7650BT 3.02 `SYSTEM.DAT` header and India 1.03 PRG filename. Exact Japanese bytes, platform identity and ARM behavior have not been checked. |
| [DMH-AP8850BT](https://www.pioneer.com.au/shop/car/multimedia-receivers/wireless-receivers/dmh-ap8850bt/) / [DMH-AP6850BT](https://www.pioneer.com.au/shop/car/multimedia-receivers/wireless-receivers/dmh-ap6850bt/) | **Catalogued; no exact update located** | Pioneer lists wireless CarPlay for both. The examined AU product pages and [India AP6850 download page](https://pioneer-india.in/download-center/product/dmh-ap6850bt/) list manuals without an update; the [Brazilian download listing](https://pioneer.com.br/downloads/) also offers AP6850 manuals only. No exact firmware image or ARM executable is available to this analysis. Their shared manual does not establish WS05 identity. |
| [DMH-W4600NEX / W4660NEX / WC5700NEX / WC6600NEX / WT7600NEX / WT76NEX / WT8600NEX / WT86NEX](https://usa.pioneer/blogs/tech-tips/firmware-version-3-09-now-available) `3.09` | **Firmware grouped, varying proof depth** | The [complete WT7600NEX OTA program](../evidence/ota-20md-23md-families.json) matches Australian Z6350BT 3.09 from `0x200` onward. Pioneer’s live index has 20 `20MD` delivery variants: each first 8 MiB matches that group after `0x200`, and later chunk CRC lists agree. Other variants lack full-byte comparison. None has a decrypted ARM executable or QEMU entry proof. |
| DMH-WT3800NEX `2.00` | **Firmware grouped** | The [complete `23MD` OTA program](../evidence/ota-20md-23md-families.json) matches Australian ZF8550BT 2.00 from `0x200` onward. Six other current `23MD` delivery variants match its first 8 MiB payload and later chunk CRC lists; their full bytes remain unchecked. No decrypted executable or ARM entry proof. |
| DMH-WT7600NEX `3.05` | **Firmware identified** | A [complete archived 3.05 ZIP](../evidence/wt7600-305-20md-archive.json) passed CRC and contains a hash-pinned `20MD`/`KM950/XNUC` program. [ZDI reports an update-verification flaw on this version](https://www.zerodayinitiative.com/advisories/ZDI-25-352/), fixed in 3.07. We have no matching updater binary, decrypted executable, QEMU entry or hardware result. |
| DMH-WT8600NEX / DMH-WC6600NEX `3.05` | **Firmware prefix identified** | The first 4096 program bytes of their archived ZIPs have model-specific headers and the same measured `0x200–0xfff` update data as the WT7600NEX 3.05 sample. [Bounded evidence](../evidence/wt7600-305-20md-archive.json). Complete package identity, vulnerability applicability and ARM behavior are unproved. |
| [DMH-WT8000NEX SPHERA](https://usa.pioneer/products/dmh-wt8000nex) US `1.03` | **Firmware identified** | Its [exact current ZIP](../evidence/us-maestro-24md-packages.json) contains a `24MD` `KB122/XNUC` program and no system member. The program differs in size and complete payload hash from EVO109DAB `KB122/XNEU` 1.03. No decrypted ARM executable or entry proof. |
| [DMH-WT6000NEX](https://usa.pioneer/products/dmh-wt6000nex) / [DMH-WT5000NEX](https://usa.pioneer/products/dmh-wt5000nex) US `3.02` | **Firmware grouped** | Both [exact current ZIPs](../evidence/us-maestro-24md-packages.json) have `24MD` program bytes from `0x200` onward identical to ZF7650BT/EVO98DAB/EVO107DAB 3.02; their `SYSTEM.DAT` bytes differ. [Pioneer describes](https://usa.pioneer/blogs/tech-tips/behind-the-scenes-of-wireless-sound-quality) a 64-bit quad-core ARM main processor and 32-bit dual-core coprocessor in these two US receivers. That does not establish the SoC or board in the Australian models. No decrypted executable, CarPlay metadata output or physical/installer proof. |
| [DMH-W3000NEX](https://usa.pioneer/products/dmh-w3000nex) / [DMH-W3050NEX](https://usa.pioneer/collections/apple-car-play/products/dmh-w3050nex) `PIO_WS02_1.1.08` | **Offline update-derived UID-0 proof; prior wireless entry rejected** | Their [exact current model ZIPs](ws02-us-1108-offline.md) contain the same complete Gemini image as DA77DAB 1.1.08. Its stock CarPlay guest rejected the older oversized-key path. Separate private rebuilt updates for each US ZIP passed modeled checks and booted UID-0 markers in ARM/QEMU. [Independent W3050 hardware modification](gemini-update-path.md) is prior art, not a Pwnoneer hardware result. No physical install or persistence proof. |
| DMH-W3000NEX `PIO_WS02_1.0.05` | **ARM proof, archived firmware** | The [exact archived image](w3000-1005-offline.md) passed stock update checks, has byte-identical CarPlay server/plugin to A5650BT 1.0.07, and ran a UID-0 command in a stock-only W3000 ARM guest under synthetic MFi/MMIO; two earlier runs agreed. No physical W3000, persistence or current 1.1.08 result. |
| [DMH-SZ500](https://jpn.pioneer/ja/carrozzeria/car_av/displayaudio/dmh-sz500/) | **Catalogued** | Pioneer Japan lists wireless CarPlay and a [WS02 1.1.00 update](https://jpn.pioneer/ja/car/dl/dmh-sz500/). Exact package bytes have not been compared with the ARM guests. |
| [SPH-OD880](https://pioneer-car.eu/sph-od880/sph-od880) | **Catalogued** | Wireless CarPlay is listed; no official firmware download is listed on its product page yet. |
| [SPH-DA360DAB](https://pioneer-car.eu/sph-da360dab/sph-da360dab) | **WS01 lineage lead** | [A5450BT reference binaries](ws01-siblings.md) embed its model string; community platform inventory agrees. No DA360 retail image or ARM guest has been checked. |
| [DMH-W2700NEX / DMH-W2770NEX](https://usa.pioneer/products/dmh-w2770nex) | **WS01 lineage identified** | [Pioneer FCC documents and A5450BT reference binaries](ws01-siblings.md) connect the pair to WS01/shared code. No exact retail firmware image or ARM guest for these models. |

The wired CarPlay [DMH-A4450BT](porting.md) is tracked separately because
its USB transport is a different entry problem.
The [WS01 sibling note](ws01-siblings.md) keeps hardware-lineage evidence
separate from exact firmware proof.

The five extractable AVH/AVIC platform images contain an identical stock
`libairplay.so`. A [direct isolated ARM probe](../evidence/avh19-airplay-aes-boundary-guest.json)
found that its AES decrypt output crosses a 16-byte guard when given 17
or 32 bytes. Its SETUP call path forwards the encrypted-key length to
that function. That direct call was an entry lead; it did not establish
network delivery. The library identity does not transfer this path to
the encrypted Z/EVO families below.
An [AVH19 auth control](../evidence/avh19-auth-setup-mfi-gate-guest.json)
reached the MFi I2C open after a normal network request, then received
`403` because the device was absent in QEMU. With a [synthetic guest-only
MFi I2C model](../evidence/avh19-synthetic-mfi-setup-guest.json), normal
auth and both 16-byte and 17-byte SETUP controls returned `200`. The
subsequent [GDB trace](../evidence/avh19-network-aes-stack-write-guest.json)
measured a network-driven byte change just beyond the 16-byte output in
the exact AVH19 guest. A [canary-boundary test](../evidence/avh19-network-canary-abort-guest.json)
also hit the stock failure call and restarted the process. Real MFi
authentication, physical behavior and code execution remain open; this
is not a UID-0 result or installer profile.
The [four other exact-image canary tests](../evidence/avh18-avic18-avic19-avic20-network-canary-guest.json)
also reached `__stack_chk_fail` under synthetic MFi responses. Immediate
DIO PID state differed between images; none is a code-execution proof.

## iDatalink models for the dashboard-data goal

The four models in the owner's Pioneer Australia screenshot, plus ZF8550BT,
are all in the matrix above. Pioneer lists **Secondary Display Support**
through a separately sold iDatalink Maestro module in a compatible vehicle.
This is a vehicle-integration feature, independent of Pwnoneer's root/ARM
support status:

| Model | Firmware group measured here | Pioneer-published Maestro support | CarPlay fields observed on Maestro output |
| --- | --- | --- | --- |
| [SPH-EVO109DAB](https://www.pioneer.com.au/shop/car/multimedia-receivers/wireless-receivers/sph-evo109dab/) | `KB122/XNEU` 1.03 | RR or RR2 | Not yet |
| [SPH-EVO107DAB](https://www.pioneer.com.au/shop/car/multimedia-receivers/wireless-receivers/sph-evo107dab/) | `KB081/XNEU` 1.70, 2.00, 3.00 and 3.02 | RR or RR2 | Not yet |
| [SPH-EVO98DAB](https://www.pioneer.com.au/shop/car/multimedia-receivers/wireless-receivers/sph-evo98dab/) | `KB082/XNEU` 1.70, 2.00, 3.00 and 3.02 | RR or RR2 | Not yet |
| [DMH-ZF7650BT](https://www.pioneer.com.au/shop/car/multimedia-receivers/wireless-receivers/dmh-zf7650bt/) | `KB083/XNES` 3.02 | RR | Not yet |
| [DMH-ZF8550BT](https://www.pioneer.com.au/shop/uncategorized/dmh-zf8550bt/) | `KB045/XNGS` 2.00 | RR | Not yet |

The [WT6000NEX service-parts excerpt](https://www.pacparts.com/images/reference/950/DMHWT6000NEX.pdf)
also names EVO107DAB and ZF7650BT in the same exploded-view family;
their media service units have different part numbers. This strengthens
the hardware-lineage lead for those two models without proving identical
boards, the Maestro output, or an installer path. EVO98DAB and EVO109DAB
are not named in that service excerpt. [WT6000NEX FCC photos and parts
listings](../evidence/wt6000-public-board.json) also leave the chip markings
unreadable and identify a media-unit revision boundary within WT6000NEX.

Pioneer's [EVO107DAB-UNI](https://pioneer-car.eu/sph-evo107dab)
and [EVO109DAB-UNI](https://pioneer-car.eu/sph-EVO109dab) descriptions
say their Luminous Bars respond to route guidance from compatible
CarPlay navigation apps; both name Apple Maps. That is product-level
evidence that guidance reaches a receiver feature in those variants.
It is not an observed iDatalink message or proof of guidance reaching
the vehicle cluster.

Pioneer's [PxLink app listing](https://play.google.com/store/apps/details?id=jp.pioneer.pxlink.prod)
also names all four pictured models and advertises firmware updates. A
[static app check](../evidence/pxlink-firmware-lead.json) found its firmware
distribution API path; [AOT analysis](../evidence/pxlink-fw-aot-1015.json)
also recovered distribution response fields including URL, hash and size.
No update response, decrypted program or
CarPlay-to-Maestro field was observed.

Pioneer also lists Maestro compatibility for the US
[WT6000NEX](https://usa.pioneer/products/dmh-wt6000nex) and
[WT5000NEX](https://usa.pioneer/products/dmh-wt5000nex). Their current
3.02 update bytes are [grouped above](../evidence/us-maestro-24md-packages.json);
receiver-to-cluster CarPlay fields have not been checked here.

This is useful prior art for the owner's Amarok cluster project. An
[iDatalink VW owner guide](https://images.idatalink.com/corporate/Content/Manuals/RR-VW/KEN-RR%28SR%29-VW01-DS-EN-OG_20140708.pdf)
shows audio metadata on a Volkswagen MFD and navigation information with
some radios. Those documents do **not** establish CarPlay Now Playing or
Route Guidance delivery from these five models, nor Maestro fitment and
cluster behavior for the owner's 2018 Amarok.
The [EVO98/EVO107 operation manual](https://www.pioneer.com.au/wp-content/uploads/2025/01/SPH-EVO98DAB-Operation-Manual.pdf)
also describes vehicle data arriving **at the receiver** through the Maestro
adapter. That documented direction must not be mistaken for proof of
receiver-to-cluster CarPlay metadata or guidance output.

For that goal, the evidence gates are: observe CarPlay metadata in the
receiver; identify its Maestro output and the fields it sends; verify a
vehicle-specific Maestro/cluster path; then compare the displayed result.
Root access and a generic Secondary Display listing prove none of those
steps by themselves.

For a new model, the order is: official update acquisition and hashes;
container/payload grouping; executable extraction; normal protocol control;
isolated ARM entry result; then physical version, storage and recovery checks.
Shared payloads reduce repeated analysis but do not justify cross-flashing or
enabling an installer on a different model.

The exact Gemini image matches are recorded in the
[cross-model evidence](../evidence/cross-model-firmware.json).

To fingerprint another official ZIP without writing its vendor contents into
this repository, run `python3 experimental/fingerprint_update.py UPDATE.zip`
from the repository root. It reports exact SHA-256 hashes through nested
ZIP/AVH containers; it does not decrypt `20MD`, `23MD`, or `24MD` program images.
