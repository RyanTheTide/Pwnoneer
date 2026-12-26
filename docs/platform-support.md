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
model. **Firmware grouped** means update bytes match, but no executable entry
has been proven. **Catalogued** means a model is known, with no suitable
package analysis yet.

| Model and exact firmware | Status | Evidence and next gate |
| --- | --- | --- |
| DMH-A5450BT `PIO_WS01_3.0.04` | **Released** | [Owner hardware result](evidence.md), [exact-build installer](a5450-install.md). |
| DMH-A5650BT `PIO_WS02_1.0.07/1.0.08` | **ARM proof** | [Extracted Gemini userspace and UID-0 guest result](a5650-offline.md). Physical ingress, storage and service checks remain. |
| [SPH-DA77DAB](https://www.pioneer.com.au/shop/car/multimedia-receivers/wireless-receivers/sph-da77dab/) `PIO_WS02_1.0.08` | **ARM proof by exact firmware identity** | Official `CUST_PIO.BIN` SHA-256 `f1054d250c1dbacdb3942d78beeb14077575823453bb3ba6c01a230ef26c90f8` is byte-identical to A5650BT 1.0.08. No DA77 hardware run. |
| DMH-AP6650BT `PIO_WS05_3.0.07` | **ARM proof** | [Extracted Gemini userspace and UID-0 guest result](ap6650-offline.md). Physical ingress, storage and service checks remain. |
| DMH-A5650BT `1.1.00`; DMH-AP6650BT `3.1.00–3.1.16` | **Tested, prior entry rejected** | New plugin accepts the normal key but rejects the earlier oversized-key path in ARM/QEMU. A new entry finding is required. |
| DMH-Z6350BT / DMH-ZF9350BT `3.09` | **Firmware grouped** | [Identical `20MD` payload after the model header](z-series.md). No extracted ARM executable yet. |
| DMH-ZF7650BT / SPH-EVO98DAB / SPH-EVO107DAB `3.02` | **Firmware grouped** | [Identical `24MD` program payload](z-series.md); system payloads differ. No extracted ARM executable yet. |
| DMH-ZF7650BT / DMH-ZF8750BT / DMH-ZF9650BT `3.00` | **Firmware grouped** | [Identical `24MD` program payload](z-series.md) across three official Latin American packages. No extracted ARM executable yet. |
| [SPH-EVO109DAB](https://pioneer-car.eu/sph-evo109dab/sph-evo109dab) `1.03` | **Firmware identified** | [Distinct `KB122/XNEU` `24MD` update](z-series.md) with a 289 MB program. No extracted ARM executable yet. |
| [DMH-AP8850BT](https://www.pioneer.com.au/shop/car/multimedia-receivers/wireless-receivers/dmh-ap8850bt/) | **Catalogued** | Wireless CarPlay is listed; no exact update package has been analyzed. |

The wired CarPlay [DMH-A4450BT](porting.md) is tracked separately because
its USB transport is a different entry problem.

For a new model, the order is: official update acquisition and hashes;
container/payload grouping; executable extraction; normal protocol control;
isolated ARM entry result; then physical version, storage and recovery checks.
Shared payloads reduce repeated analysis but do not justify cross-flashing or
enabling an installer on a different model.

To fingerprint another official ZIP without writing its vendor contents into
this repository, run `python3 experimental/fingerprint_update.py UPDATE.zip`
from the repository root. It reports exact SHA-256 hashes through nested
ZIP/AVH containers; it does not decrypt `20MD` or `24MD` program images.
