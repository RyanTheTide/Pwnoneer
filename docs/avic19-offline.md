# AVIC-Z920DAB and Z720DAB 1.07: ARM RTSP response

Pioneer Australia's [update instructions](https://www.pioneer.com.au/wp-content/uploads/2024/06/AVIC-Z720DAB-Firmware-Update-Instruction.pdf)
name both AVIC-Z920DAB and AVIC-Z720DAB for the same
[AVIC19 1.07 package](https://www.pioneer.com.au/wp-content/uploads/2024/06/19MY_FW-Update_v1_070100_AVIC.zip).
The official ZIP has SHA-256
`2b3546b48dba97d6ddc86924593580ba9d14de49da2bc2a6bc5de3b60afe60aa`;
its CRC check passed. No vendor firmware is committed to Pwnoneer.

`AVIC19/PLATFORM/PJ190PLT.PRG` is 449,617,752 bytes. The
[read-only sparse extractor](../experimental/avh19/extract_sparse_prg.py)
produced a 1,073,737,728-byte ext4 image, SHA-256
`eac9a48710f14aaa9601b30f76105aa33b85c9e1cdb40bdc40133efc30c5c490`.
Its `build.prop` reports Android 4.2.2, ARMv7, i.MX6 and
`WL_v1.070100`. The stock boot ramdisk SHA-256 is
`d70364fc2049a9ee80234419e3e0215f984fef59b71950b198cbd9275ed0f620`.
Its `init` binary is byte-identical to the tested AVIC18/20 stock init,
while its boot ramdisk and platform image are distinct.

The five measured CarPlay service files—`DIOPlayer`,
`SMARTPHONEPlayer`, `libairplay.so`, `libdioserver.so` and `libiosmgr.so`—are
byte-identical to the extracted AVH-Z9200DAB 1.07 versions. That is
component identity, not full filesystem identity or physical
compatibility. The [evidence record](../evidence/avic19-z920-z720-offline.json)
pins the hashes and guest result.

The baseline [exact-profile full-init ARM/QEMU guest](../experimental/avh19/full_init_guest.py)
mounted this platform read-only and used the stock AVIC19 `init` binary
with guest-only support files. It exited normally with `DataManager`,
`SettingServer`, `SMARTPHONEPlayer` and `DIOPlayer` alive. Binder checks
found both `IOSMgr` and `DIOPlayer`. `mediaserver` was not alive in the
final snapshot; the only recorded tombstones were `surfaceflinger` in
the display-less guest. No `SMP_DeviceService`, iAP2 phone event or RTSP
port 7000 listener appeared.

That baseline proved offline ARM service startup for the exact shared
update. The synthetic run below adds a listener. A real iAP2 connection,
model-matched entry and recovery path remain open.

## Synthetic guest RTSP listener

The [AVH19 guest recipe](../experimental/avh19/README.md#guest-only-rtsp-listener-proof)
was run again with this **exact AVIC19 platform and boot ramdisk**. Ten
stock media, DIO, Binder and setting components matched the AVH19 image
byte for byte, including `libdioserver.so` and `libiosmgr.so`; the stock
`SMARTPHONEPlayer` also matches. With explicitly synthetic guest-only
audio, iAP2-ready, wireless setup and Bluetooth inputs, stock `DIOPlayer`
owned a TCP port **7000** listener. [Exact component hashes and QEMU
result](../evidence/avic19-rtsp-listener-guest.json).

Another [exact-image guest run](../evidence/avh19-avic19-avic20-rtsp-options-guest.json)
sent one loopback `OPTIONS` request to stock `DIOPlayer` and received
`RTSP/1.0 200 OK`. The guest logged a DIO tombstone, so this is not a
stable-session result. It applies to the one official AVIC19 1.07 update
named for both models. It does not prove an iPhone handshake, root entry,
persistence or physical receiver behavior.

Reproduce with the matching ARM kernel/module environment in the
[AVH19 guest recipe](../experimental/avh19/README.md):

```sh
python3 experimental/avh19/extract_sparse_prg.py UPDATE.zip platform.img \
  --member AVIC19/PLATFORM/PJ190PLT.PRG
python3 experimental/avh19/extract_boot_ramdisk.py UPDATE.zip ramdisk.gz \
  --profile avic19-z920-z720-1.07
python3 experimental/avh19/full_init_guest.py \
  --profile avic19-z920-z720-1.07 --ramdisk ramdisk.gz \
  --busybox BUSYBOX_ARM_STATIC --modules MATCHING_ARM_MODULES_KERNEL_DIR \
  --binder binder-ipc7/binder_linux.ko --kernel ARM_KERNEL \
  --platform platform.img --initrd avic19-full.cpio.gz \
  --log avic19-full.log --result avic19-full.json \
  --wait-audio-policy --guest-root-media \
  --guest-ios-status-shim guest-ios-ready.so \
  --guest-dio-trace-shim guest-dio-listener.so --guest-rtsp-options
```

## Synthetic MFi SETUP controls

On this **exact AVIC19** platform and ramdisk, stock AirPlay returned
auth `200` and SETUP `200` for both 16-byte and 17-byte encrypted-key
plists with guest-only MFi I2C responses. DIO's PID was unchanged across
each request. [Paired results](../evidence/avh18-avic18-avic19-avic20-setup-guest.json).
An [exact AVIC19 GDB trace](../evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json)
then recorded `MFiSAP_Decrypt` length `17`, output at `sp+0x50`, and
the byte at `sp+0x60` changing across the network call. A separate
[bounded 160-byte SETUP test](../evidence/avh18-avic18-avic19-avic20-network-canary-guest.json)
changed the stock canary and reached `__stack_chk_fail`. The original
DIO PID was absent at the immediate post-request check. Real-chip
authentication, code execution and physical behavior remain unproved.
