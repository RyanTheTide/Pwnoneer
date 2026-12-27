# Porting Pwnoneer across receivers

The same Pioneer UI does not establish the same CarPlay binary, network
entry, or boot loader. A model becomes an installer target only after four
independent profiles are measured:

| Profile | Required evidence | Current example |
| --- | --- | --- |
| **Transport** | A benign connection and exact listener identity. Keep Wi-Fi RTSP and wired USB/iAP2/NCM as separate adapters. | A5450BT: receiver hotspot TCP 7000. A4450BT: wired-only; its USB session is not mapped. |
| **Entry binary** | Exact installed server/plugin hashes, normal authentication and 16-byte SETUP, matched fault/control in an isolated guest, target-specific continuation. | A5450BT WS01 physical. A5650BT WS02 1.0.07/08 QEMU only; 1.1.00 rejects this key path. |
| **Stage** | Proven removable-media or network file path, authenticated temporary console, expected UID. | A5450BT `/media/sd*/proof.sh`. Do not infer this path for another model. |
| **Persistence** | Stock writable loader path, original driver size/hash/ABI/exports, two verified backups, reversible marker, two cold boots and service-health checks. | A5450BT physical. A5650BT 1.0.08 stock `gocsdk` two-boot QEMU marker only. |

The installer should resolve these profiles from **exact evidence**, never
from a model-name prefix or visual similarity. Before an NVM write it must
pin the installed SoC version, server/plugin/GOC hashes, original driver
hash and size, writable mount, and recovery copy. A profile may advertise
`research`, `offline-entry`, `offline-persistence`, or `physical-install`;
only the last may enable installation.

The [experimental candidate generator](../experimental/multimodel/README.md)
packages offline-proven WS02/WS05 builds separately from the released WS01
installer. Its explicit experimental flag and exact hash gates keep those
candidates from being mistaken for physical support.

## Candidate matrix

| Family | Evidence now | Missing for installation |
| --- | --- | --- |
| DMH-A5450BT WS01 3.0.04 | Physical root and cold-boot console | Already the released exact-build profile. Other regional builds need their own GOC/NVM checks. |
| AVH-Z9150BT AVH18 1.08 | [Exact guest network stack write](../evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json) at 17 bytes and [stock canary failure](../evidence/avh18-avic18-avic19-avic20-network-canary-guest.json) at 160 bytes under synthetic MFi; DIO/iAP2 libraries differ from AVH19 | Determine exploitability despite the canary and real-chip behavior, then prove UID-0, boot path and physical recovery. No root proof. |
| AVH-Z9100DAB / Z9100BT European AVH18 1.08 | [All 23 AVH18 members match](../evidence/avh18-cross-region.json) the tested Australian Z9150BT package | Verify installed version and physical recovery for each; offline synthetic-MFi stack-write result transfers by exact package identity. No UID-0 proof. |
| AVIC-Z910DAB / Z710DAB AVIC18 1.06 | [Exact guest network stack write](../evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json) at 17 bytes and [stock canary failure](../evidence/avh18-avic18-avic19-avic20-network-canary-guest.json) at 160 bytes under synthetic MFi | Determine exploitability despite the canary and real-chip behavior, then prove UID-0 and physical recovery for each model. No root proof. |
| AVIC-Z920DAB / Z720DAB AVIC19 1.07 | [Exact guest network stack write](../evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json) at 17 bytes and [stock canary failure](../evidence/avh18-avic18-avic19-avic20-network-canary-guest.json) at 160 bytes under synthetic MFi | Determine exploitability despite the canary and real-chip behavior, then prove UID-0 and physical recovery for each model. No root proof. |
| AVH-Z9200DAB AVH19 1.07 | [Network stack write](../evidence/avh19-network-aes-stack-write-guest.json) at 17 bytes and [stock canary failure](../evidence/avh19-network-canary-abort-guest.json) at 160 bytes in the exact synthetic-MFi ARM guest | Determine exploitability under the canary and real MFi conditions, then prove UID-0, boot path and physical recovery. No root or hardware proof. |
| AVIC-Z930DAB AVIC20 1.06 | [Exact guest network stack write](../evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json) at 17 bytes and [stock canary failure](../evidence/avh18-avic18-avic19-avic20-network-canary-guest.json) at 160 bytes under synthetic MFi | Determine exploitability despite the canary and real-chip behavior, then prove UID-0, boot and physical recovery. No root proof. |
| AVIC-Z630BT / Z730DAB / Z830DAB / Z930DAB European AVIC20 1.06 | [All 35 update files match](../evidence/avic20-cross-region.json) the Australian AVIC20 image with a [synthetic stack-write result](../evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json) | Independent installed-version, real-chip and physical recovery gates for each model; camper variants are excluded. |
| AVH-Z9250BT regional AVH19 1.07 | [All 23 AVH19 members match](../evidence/avh19-cross-region.json) the tested Z9200DAB image | Offline synthetic-MFi network stack-write result transfers by exact package identity; installed version, real-chip behavior and physical recovery remain independent gates. |
| AVH-W4500NEX regional AVH19 | Same generation in [independent firmware tooling](https://github.com/LennartF22/pioneer-firmware) | Exact regional package/installed binary hashes and its own ARM/physical gates. |
| DMH-W2700NEX / DMH-W2770NEX | [Pioneer FCC lineage evidence](ws01-siblings.md): same hardware/software as each other; test build named `PIO_WS01_0.1.10` | An exact retail firmware image/readback, server/plugin hashes, ARM guest and physical storage gates. Do not infer A5450BT binary identity. |
| SPH-DA360DAB | [Community WS01 platform lead](ws01-siblings.md) and official wireless CarPlay listing | Exact firmware image/readback and independent ARM/physical gates. |
| DMH-A5650BT WS02 1.0.07/1.0.08 | Official binary matches; QEMU UID-0 command and stock GOC two-boot wrapper marker | Physical USB ingress, installed hash/NVM readback, reversible YAFFS2 boot and Bluetooth checks. |
| SPH-DA77DAB WS02 1.0.07/1.0.08 | [Official image comparisons](../evidence/cross-model-firmware.json) match A5650BT at both versions, whose full ARM guests produced UID-0 markers | Physical model/version/ingress and persistence checks. Firmware identity transfers the offline proof, not physical compatibility. |
| DMH-A5650BT WS02 1.1.00 | Same server, changed plugin; 16-byte key accepted, 17+ rejected in QEMU. [Private rebuilt update](gemini-update-path.md) passes modeled checks and recarved rootfs runs a UID-0 boot marker in ARM/QEMU. | Physical modified-update acceptance, boot/recovery and persistence checks. Existing oversized-key payload cannot be retargeted by gadget offsets. |
| SPH-DA77DAB WS02 1.1.08 | [Exact official-image guest](da77-1108-offline.md): server/plugin match A5650BT 1.1.00; 16-byte SETUP 200 and 17-byte key 466. Rebuilt update boots UID-0 marker in generic ARM/QEMU. | Physical modified-update acceptance, boot/recovery and persistence checks. No wireless root proof for this latest build. |
| DMH-A4450BT SC01-220516 | [Official AU product](https://www.pioneer.com.au/shop/car/multimedia-receivers/av-receivers/dmh-a4450bt/) says wired CarPlay/no Wi-Fi; [official update](https://www.pioneer.com.au/wp-content/uploads/2022/09/DMH-A4450BT-update-26.09.22.zip) has SC01 header | Extract and hash its CarPlay code, map USB iAP2/NCM and listener, then investigate an exact entry and boot path. |
| DMH-AP6650BT WS05 3.0.07 | [Offline matrix](ap6650-offline.md): QEMU UID-0 command and stock GOC two-boot marker | Exact physical version/hash, USB stage, NAND backup, YAFFS2 and service-health checks. |
| SPH-PF97BT WS05 3.0.07 | [Exact official-image match](../evidence/cross-model-firmware.json) with AP6650BT 3.0.07 transfers the firmware-derived ARM proof | PF97 physical version, ingress, stock-driver readback, storage and service checks. |
| DMH-AP6650BT WS05 3.1.16 | Newer plugin rejects 17-byte key with 466. [Private rebuilt update](gemini-update-path.md) passes modeled checks and recarved rootfs runs a UID-0 boot marker in ARM/QEMU. | Physical modified-update acceptance, boot/recovery and persistence checks. Older gadget addresses do not bypass the ingress gate. |
| DMH-AP6650BT WS05 3.1.00/3.1.12 | Same newer plugin bytes as 3.1.16 | Independent modified-update ARM and hardware gates for those exact package versions. |
| DMH-W3000NEX / DMH-W3050NEX WS02 1.1.08 | [Exact ZIP and complete-image identity](ws02-us-1108-offline.md) with DA77DAB 1.1.08; separate modified-update ARM boot markers for both US ZIPs. Independent W3050NEX hardware modification remains prior art. | Physical modified-update acceptance, model-specific boot/recovery, storage and persistence checks. The older wireless oversized-key entry is rejected by this stock plugin. |
| DMH-W3000NEX WS02 1.0.05 | [Two-run UID-0 guest proof](w3000-1005-offline.md) from its exact archived update, with matching stock server/plugin and GOC service binaries | Physical installed-version and ingress proof, storage readback, YAFFS2 persistence and recovery. The 1.0.05 result does not cover current 1.1.08. |
| SPH-PF97BT WS05 3.1.16 | Exact official-image match with AP6650BT 3.1.16; [own update-profile ARM boot proof](gemini-update-path.md) | Physical PF97 modified-update acceptance, boot/recovery and persistence checks. |
| DMH-Z6350BT / DMH-ZF9350BT / SPH-EVO64DAB / SPH-EVO93DAB / DMH-WT7600NEX 3.09 | [Full `20MD` comparison](../evidence/ota-20md-23md-families.json): WT7600NEX current OTA matches the Australian Z6350BT program after offset 512; the four earlier checked packages also share that tail | Decode image, extract exact CarPlay binary, map transport and boot loader. Other indexed 3.09 models have first-chunk and manifest evidence only. |
| DMH-WT7600NEX 3.05; WT8600NEX / WC6600NEX 3.05 prefix | [Archived WT7600NEX ZIP and bounded sibling prefixes](../evidence/wt7600-305-20md-archive.json) show `20MD`/`XNUC` with a common measured update prefix | Recover a matching updater/public key or decrypted image, then run an exact ARM guest. ZDI's 3.05 finding is WT7600NEX-specific; no installer profile. |
| DMH-Z6350BT 3.05 India / Australian `CS` | [Complete programs](../evidence/z6350-305-cross-region.json) match WT7600NEX 3.05 from offset `0x200` through EOF | Obtain installed updater or plaintext image, then prove entry, recovery and persistence on Z6350BT itself. Shared program bytes do not transfer WT7600NEX's advisory or authorize an installer. |
| DMH-Z6350BT / DMH-WT7600NEX 2.01 | [Complete 2.01 programs](../evidence/wt7600-z6350-201-cross-region.json) are byte-identical from offset `0x200`; conventional shared-RSA hypotheses were negative | Obtain this generation's updater verifier/key or a matching read-only image before any exact ARM guest. |
| DMH-ZF7650BT / SPH-EVO98DAB / SPH-EVO107DAB / DMH-WT6000NEX / DMH-WT5000NEX 3.02 | [Exact US package comparison](../evidence/us-maestro-24md-packages.json): the two US `KB081/XNUC` and `KB084/XNUC` programs join the previously measured `24MD` payload group from offset 512 | Extract executable program, then independent entry and service gates. `SYSTEM.DAT` differs. |
| DMH-ZF7650BT / DMH-ZF9650BT India 1.03 | [Direct official PRG and model-specific procedure](../evidence/zf7650-9650-103-prg.json), high entropy without a plaintext `24MD` header | Identify the PRG wrapper and obtain executable bytes; do not infer identity with the Australian 3.02 update. |
| DMH-ZF7650BT India 1.0403 | [Exact direct AVH package](../evidence/zf7650-10403-direct-avh.json): one `24MD` program, 224,976,368 bytes, no raw executable marker | Extract executable program, then independent entry and service gates. Its payload differs from later 2.00/3.00/3.02. |
| SPH-EVO98DAB / SPH-EVO107DAB 1.70 | [Official older-package comparison](../evidence/z24md-evo-170.json): `24MD` program bytes from `0x200` onward are identical, with differing model headers | Extract executable program, then independent entry and service gates. This older group differs from 3.02. |
| DMH-ZF8550BT / DMH-WT3800NEX 2.00 | [Full `23MD` comparison](../evidence/ota-20md-23md-families.json): WT3800NEX current OTA matches the Australian ZF8550BT program after offset 512 | Independent extraction, entry and service gates. Other indexed 2.00 models have first-chunk and manifest evidence only. |
| SPH-EVO98DAB / SPH-EVO107DAB / SPH-DA97DAB 2.00 | [Exact package comparison](../evidence/evo-24md-200-300-packages.json): three European `24MD` programs match from offset 512 | Extract executable program, then independent entry and service gates. This payload differs from 1.70, 3.00 and 3.02. |
| DMH-ZF7650BT / DMH-ZF8750BT / DMH-ZF9650BT / SPH-DA97DAB / SPH-EVO107DAB / SPH-EVO98DAB 3.00 | [Official package comparison](z-series.md): three Latin American and three European `24MD` program payloads are identical | Extract executable program, then independent entry and service gates. This program differs from 3.02. |
| SPH-EVO109DAB 1.03 | [Official package comparison](z-series.md): `KB122/XNEU` `24MD` program and `DMH-SF1000` system | Independent extraction, entry and service gates. |
| DMH-WT8000NEX 1.03 | [Exact US ZIP](../evidence/us-maestro-24md-packages.json): `KB122/XNUC` `24MD` program with no system member; payload and size differ from EVO109DAB `KB122/XNEU` | Independent executable extraction, entry and service gates. Shared platform label does not transfer a result. |

Wired CarPlay can carry IP over USB after iAP2 negotiation, but that does
not turn an ordinary USB host port into the A5450BT hotspot. The wired
adapter needs its own USB role, interface, address, and authentication
evidence before a generic RTSP client can use it. The A4450BT is therefore
a plausible *port*, not an easy `--interface` switch.

This matrix is a research gate, not a compatibility claim for the listed
candidate models.
