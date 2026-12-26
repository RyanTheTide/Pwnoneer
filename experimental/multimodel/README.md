# Experimental exact-build installer candidates

The root `install.py` and stable ZIP remain the **physically verified
A5450BT WS01** installer. Two generated ZIPs under `dist/` are separate,
offline-proven candidates:

| Package | SoC gate | QEMU evidence | Physical status |
| --- | --- | --- | --- |
| `a5650-ws02-1.0.07-08` | `PIO_WS02_1.0.07` or `1.0.08` | Full-network UID-0 command; stock `gocsdk` two-boot marker and launcher | No A5650BT root or NVM install proved on hardware. |
| `ap6650-ws05-3.0.07` | `PIO_WS05_3.0.07` | Full-network UID-0 command; stock `gocsdk` two-boot marker and launcher | No AP6650BT hardware test. |

Both packages use the same self-authored 1,120,764-byte hard-float wrapper
and stock-driver hash because their official GOC loader binaries are
byte-identical. They use **different CarPlay server/plugin hashes and
gadget addresses**. A5650BT 1.1.00 and AP6650BT 3.1.00+ reject this
oversized-key path.

These are **not supported release installers**. Each candidate requires
`--experimental-offline-profile` before staging or sending a request.
It checks the exact installed version, server, plugin, GOC and NVM-driver
hashes, size and writable mount before modifying NVM. Pre-root RTSP
banner, SSID and route checks occur before the one malformed request.
The physical USB mount path, YAFFS2 state, Bluetooth behavior and
cold-boot console still require confirmation. Do not use a candidate on
a different model or newer firmware.

`build_profiles.py` generates both ZIPs from explicit profile constants.
`wrapper-console-hardfloat.so` is self-authored from `bundle/wrapper.c`;
no Pioneer firmware or vendor stock driver is redistributed.
