# DMH-A5650BT experimental candidate

This profile is pinned to official SoC PIO_WS02_1.0.0[78] CarPlay/GOC binaries and has QEMU root-command and boot-wrapper proof only. Physical USB stage, installed NVM hash, YAFFS2, Bluetooth and cold-boot behavior are unverified. Do not use the A5450BT stable installer on this model.

Run `python3 install.py --self-check` before review. The experimental flag is required before a real attempt. A stock-driver backup and exact hash gates are mandatory before NVM writes. The bundled `proof.sh` runs from `/media/sd*`; that physical mount path is not yet confirmed for this model.
