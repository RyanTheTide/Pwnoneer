# Wireless CarPlay target matrix

Goal: give each widely available Pioneer wireless CarPlay model an exact
firmware identity, an extracted ARM implementation, and a reproducible
isolated ARM result. Start with models listed by [Pioneer Australia](https://www.pioneer.com.au/shop/car/multimedia-receivers/wireless-receivers/dmh-z6350bt/),
then add regional siblings by firmware hash. A product feature or similar
model name is not an exploit proof.

| Target and exact firmware | Package relationship | ARM evidence | Physical installer |
| --- | --- | --- | --- |
| DMH-A5450BT WS01 3.0.04 | Gemini, exact owner build | Isolated proof and owner hardware root | Released exact-build path |
| DMH-A5650BT WS02 1.0.07/1.0.08 | Gemini, extracted server/plugin | [Full ARM guest UID-0 marker on 1.0.08](a5650-offline.md) | No |
| [SPH-DA77DAB](https://www.pioneer.com.au/shop/car/multimedia-receivers/wireless-receivers/sph-da77dab/) WS02 1.0.08 | Official `CUST_PIO.BIN` SHA-256 `f1054d250c1dbacdb3942d78beeb14077575823453bb3ba6c01a230ef26c90f8`, exactly A5650BT 1.0.08 | Same firmware-derived ARM proof; no DA77 hardware run | No |
| DMH-AP6650BT WS05 3.0.07 | Gemini, extracted server/plugin | [Full ARM guest UID-0 marker](ap6650-offline.md) | No |
| DMH-A5650BT 1.1.00 / DMH-AP6650BT 3.1.00–3.1.16 | New CarPlay plugin | ARM guest rejects the prior oversized-key entry | No |
| DMH-Z6350BT / DMH-ZF9350BT 3.09 | [Shared `20MD` payload](z-series.md) | No extracted ARM executable yet | No |
| DMH-ZF7650BT / SPH-EVO98DAB / SPH-EVO107DAB 3.02 | [Shared `24MD` program payload](z-series.md) | No extracted ARM executable yet | No |
| DMH-ZF7650BT / DMH-ZF8750BT / DMH-ZF9650BT 3.00 | [Shared `24MD` program payload](z-series.md) from three official Latin American packages | No extracted ARM executable yet | No |
| [SPH-EVO109DAB](https://pioneer-car.eu/sph-evo109dab/sph-evo109dab) 1.03 | [Distinct `KB122/XNEU` `24MD` update](z-series.md) with 289 MB program | No extracted ARM executable yet | No |
| [DMH-AP8850BT](https://www.pioneer.com.au/shop/car/multimedia-receivers/wireless-receivers/dmh-ap8850bt/) | Wireless CarPlay is listed; no exact update package analyzed | None | No |

For a new model, the order is: official update acquisition and hashes;
container/payload grouping; executable extraction; normal protocol control;
isolated ARM entry result; then physical version, storage and recovery checks.
Shared payloads reduce repeated analysis but do not justify cross-flashing or
enabling an installer on a different model.

To fingerprint another official ZIP without writing its vendor contents into
this repository, run `python3 experimental/fingerprint_update.py UPDATE.zip`.
It reports exact SHA-256 hashes through nested ZIP/AVH containers; it does not
decrypt `20MD` or `24MD` program images.
