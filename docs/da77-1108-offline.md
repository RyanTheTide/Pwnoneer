# SPH-DA77DAB 1.1.08: exact firmware ARM result

Pioneer Europe's [official 1.1.08 ZIP](https://pioneer03.s3.amazonaws.com/firmware/SPH-DA77DAB_FW_Ver1108.zip)
has SHA-256 `ee9be5e5a893dd176f0dfed58cc8376f0062ba5b19542e998e47e20131007d6d`.
Its 157,204,480-byte Gemini image has SHA-256
`3a44761785bb3638480e8f47a0726d844968298c252988b1c080c2f3f86cc202`
and identifies `PIO_WS02_1.1.08`.

The extracted `apple_carplay_server` and `libcarplay_plugin.so` have
SHA-256 values `ca55ebbb8766d19ee55dc813465ce5ddd664da784478d2eb643b6031c10b2dd8`
and `a447a50718a1ed3c99e4eccb6569f5f225c7c36819f029e77b7f6259f41379d5`.
Both are byte-identical to the A5650BT 1.1.00 counterparts. An isolated
ARM/QEMU guest built from the **DA77 1.1.08 rootfs, SDK and app** brought
up the listener: `/auth-setup` and a normal 16-byte SETUP returned 200;
a 17-byte key returned RTSP 466; OPTIONS still returned 200 afterward.
This independently confirms the newer key-length gate on these exact
DA77 bytes. It does not establish root from wireless CarPlay on 1.1.08.
[Component hashes and guest responses](../evidence/da77-1108-offline.json).

The [private update boot probe](gemini-update-path.md) also ran twice
from this exact official ZIP. A rebuilt image passed all modeled checks
(17/17 partition MD5s and 85/85 chunk literals), and its recarved
rootfs printed `DA77_UPDATE_GUEST_UID=0` during generic ARM/QEMU boot.
The stock-rootfs control did not. The modified ZIP was deleted after
each run. [Two-run proof](../evidence/da77-1108-update-boot.json).

Pioneer's current [W3000NEX and W3050NEX 1.1.08 ZIPs](ws02-us-1108-offline.md)
have now been measured directly. Their complete `CUST_PIO.BIN` images
have the same SHA-256 as this DA77DAB image, closing the earlier
indirect MD5-prefix lineage lead. An [independent W3050NEX project](https://github.com/TechIdiots-LLC/W3050NEX-firmware/tree/783b8df57c446191b035fa09d70c416f9eb23dd4)
also reports a physical modified-update boot on its own unit. That
hardware result does not establish DA77 physical update acceptance or
permission to cross-flash these model-specific packages.

No modified DA77 image has been installed on hardware here. Physical
update acceptance, installed first-stage recovery, persistence and any
vehicle-cluster metadata output remain unverified. There is no DA77
installer profile.
