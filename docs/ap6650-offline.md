# AP6650BT WS05: offline version matrix

The higher-end [DMH-AP6650BT](https://www.pioneer.com.au/shop/car/multimedia-receivers/wireless-receivers/dmh-ap6650bt/)
does share a Techwin/Sunplus lineage, but support is **version-specific**.
Official Australian 3.0.07, 3.1.00, 3.1.12 and 3.1.16 firmware packages
were examined offline. Their CarPlay server, `gocsdk`, and `libGbtsTask.so`
are byte-identical across those versions. The CarPlay plugin changes
between 3.0.07 and 3.1.00.

| SoC version | Plugin SHA-256 | Isolated ARM/QEMU outcome |
| --- | --- | --- |
| **WS05 3.0.07** | `4cb36f5db18f0fbe777bafdd439cc2623e9aa25c03438ea4525d5e2101b32645` | Benign SETUP 200; K/M selected fault addresses; stock-server marker wrote `uid=0(root)`. |
| WS05 3.1.00 / 3.1.12 | `a447a50718a1ed3c99e4eccb6569f5f225c7c36819f029e77b7f6259f41379d5` | Same plugin bytes as tested 3.1.16. Full guests for these two versions were not run. |
| **WS05 3.1.16** | same newer plugin | Benign 16-byte SETUP 200; 17-byte key rejected with RTSP 466; listener stayed live. |

The 3.0.07 server has its own stable gadget addresses, different from
A5650BT. A separate fresh full-userspace QEMU boot used them to call
stock `system()` with a harmless `id` marker. This is **offline root
command execution**, not physical AP6650BT access.

The stock AP6650BT 3.0.07 `gocsdk` and embedded hard-float GOC driver also
match the A5650BT line. A same-size marker wrapper loaded the untouched
stock companion in a guest and wrote one marker line after its first
boot and two after its second, retaining both driver hashes. QEMU used
ext4 for writable NVM and had no physical Bluetooth UART. The wrapper
ABI/loader behavior is proved offline; YAFFS2, Bluetooth operation and
physical boot are not.

The [curated evidence](../evidence/ap6650-offline.json) records exact
hashes and gate results. **The released installer ZIP is still A5450BT
WS01-only.** Do not infer AP6650BT support from the similar UI, the old
QEMU result, or its GOC overlap. A physical 3.0.07 unit would require
installed-binary readback, its own USB stage and stock-driver backup,
and a reversible cold-boot test. The current 3.1.x plugin rejects this
oversized-key path.
