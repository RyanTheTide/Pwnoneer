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

The 3.1.16 plugin is byte-identical to A5650BT 1.1.00. Its
[ARM instruction gate](../evidence/gemini-key-gate.json) checks that the
retrieved SETUP key length equals 16 before decryption; the 3.0.07
root-command path requires a longer key and does not cross this gate.

The official 3.1.16 Gemini update passes every [modeled stock-package
integrity check](gemini-update-path.md) used by independent WS02 prior
art. A private rebuilt 3.1.16 update also passes those checks; its
recarved rootfs executes a harmless UID-0 boot marker in generic ARM/QEMU,
while the stock control does not. This is a separate **offline
update-derived execution proof**, not a physical modified-image install
or persistent AP6650BT root path.

Pioneer Europe's [SPH-PF97BT 3.0.07 update](https://pioneer03.s3.amazonaws.com/firmware/SPH-PF97BT_FW_Ver3007.zip)
contains a byte-identical `CUST_PIO.BIN` (SHA-256
`0d9dfedfd8c675e0932a27bf015e76ed1ffc88890020062f5ccf75467d969ddd`).
Its current [3.1.16 update](https://pioneer03.s3.amazonaws.com/firmware/SPH-PF97BT_FW_Ver3116.zip)
also matches the AP6650BT 3.1.16 image byte for byte (SHA-256
`44b00b9e59ce6c61f398dc05b3c02d2a0bb8423b86752dae28cd42c8b3a9def1`).
Thus the offline result and the newer rejection gate apply to those exact
PF97 firmware images. Physical PF97 ingress and persistence remain untested.
The [PF97BT 3.1.16 update profile](gemini-update-path.md) independently
reproduced the same offline UID-0 boot-marker gate from its own official
ZIP. That is still separate from physical PF97 update acceptance.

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
