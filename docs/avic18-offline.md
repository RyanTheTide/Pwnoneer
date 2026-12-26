# AVIC-Z910DAB and Z710DAB 1.06: ARM RTSP response

Pioneer Australia's [update instructions](https://www.pioneer.com.au/wp-content/uploads/2024/06/AVIC-Z710DAB-Firmware-Update-Instruction.pdf)
name both AVIC-Z910DAB and AVIC-Z710DAB for the same
[AVIC18 1.06 package](https://www.pioneer.com.au/wp-content/uploads/2024/06/18MY_FW-Update_v1_06_AVIC.zip).
The official ZIP has SHA-256
`dd6a603e362d0f0a83017f389cbacd9aead100570ffe50bc4821a63d7075e3fe`;
its CRC check passed. No vendor firmware is committed to Pwnoneer.

`AVIC18/PLATFORM/PJ180PLT.PRG` is 449,548,092 bytes. The
[read-only sparse extractor](../experimental/avh19/extract_sparse_prg.py)
produced a 1,073,737,728-byte ext4 image, SHA-256
`81350331f73b5cc17f5c8bff3cd337e52e49949150932c0159eca5b52b2113fb`.
Its `build.prop` reports Android 4.2.2, ARMv7, i.MX6 and
`WL_v1.060000`. The stock boot ramdisk SHA-256 is
`8aace323817adfa26ee99dd83bc9ab723eb64bc07ac34305f1f71d030d8828bf`.
Its `init` binary is byte-identical to the tested AVIC20 stock init,
while its boot ramdisk and platform image are distinct.

The five measured CarPlay service files—`DIOPlayer`,
`SMARTPHONEPlayer`, `libairplay.so`, `libdioserver.so` and `libiosmgr.so`—are
byte-identical to the extracted AVH-Z9150BT 1.08 versions. That establishes
component identity, not full filesystem identity or physical compatibility.
The [evidence record](../evidence/avic18-z910-z710-offline.json) pins every
hash and the guest result.
Since `libdioserver.so` and `SMARTPHONEPlayer` match AVH18 byte for byte,
the [AVH18 static activation call check](avh18-offline.md) covers these two
AVIC18 components too. This does not prove the callback ran in either guest.

The [exact-profile full-init ARM/QEMU guest](../experimental/avh19/full_init_guest.py)
mounted this platform read-only and used the stock AVIC18 `init` binary
with guest-only support files. It exited normally with `DataManager`,
`SettingServer`, `SMARTPHONEPlayer` and `DIOPlayer` alive. Binder checks
found both `IOSMgr` and `DIOPlayer`. `mediaserver` was not alive in the
final snapshot; the only recorded tombstones were `surfaceflinger` in
the display-less guest. No `SMP_DeviceService`, iAP2 phone event or RTSP
port 7000 listener appeared.

That baseline proves offline ARM service startup for the exact shared
update. It does not prove a real CarPlay session.

## Synthetic guest RTSP response

The hash-pinned AVH18/AVIC18 `IOSMgr` shim and shared DIO guest shim were
run with this **exact AVIC18 platform and boot ramdisk**. With guest-only
audio, iAP2-ready, wireless setup and Bluetooth inputs, stock `DIOPlayer`
owned port 7000 and answered one loopback OPTIONS request with
`RTSP/1.0 200 OK`. [Exact inputs, hashes and
result](../evidence/avh18-avic18-rtsp-options-guest.json).

This is one offline protocol response for the official package named for
both AVIC models. It does not prove a real iPhone handshake, UID-0 entry,
persistence or physical receiver behavior. A real iAP2 connection and
model-matched entry/recovery path remain open.

Reproduce with the matching ARM kernel/module environment in the
[AVH19 guest recipe](../experimental/avh19/README.md):

```sh
python3 experimental/avh19/extract_sparse_prg.py UPDATE.zip platform.img \
  --member AVIC18/PLATFORM/PJ180PLT.PRG
python3 experimental/avh19/extract_boot_ramdisk.py UPDATE.zip ramdisk.gz \
  --profile avic18-z910-z710-1.06
python3 experimental/avh19/full_init_guest.py \
  --profile avic18-z910-z710-1.06 --ramdisk ramdisk.gz \
  --busybox BUSYBOX_ARM_STATIC --modules MATCHING_ARM_MODULES_KERNEL_DIR \
  --binder binder-ipc7/binder_linux.ko --kernel ARM_KERNEL \
  --platform platform.img --initrd avic18-full.cpio.gz \
  --log avic18-full.log --result avic18-full.json \
  --wait-audio-policy --guest-root-media \
  --guest-ios-status-shim guest-avh18-ios-ready.so \
  --guest-dio-trace-shim guest-dio-listener.so --guest-rtsp-options
```

## Synthetic MFi SETUP controls

The same paired guest-only MFi I2C controls ran on this **exact AVIC18**
platform and ramdisk. Stock AirPlay returned auth `200` and SETUP `200`
with both 16-byte and 17-byte encrypted keys; DIO's PID was unchanged
across each request. [Hash-pinned results](../evidence/avh18-avic18-avic19-avic20-setup-guest.json).
An [exact AVIC18 GDB trace](../evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json)
then recorded `MFiSAP_Decrypt` length `17`, output at `sp+0x50`, and
the byte at `sp+0x60` changing across the network call. A separate
[bounded 160-byte SETUP test](../evidence/avh18-avic18-avic19-avic20-network-canary-guest.json)
changed the stock canary and reached `__stack_chk_fail`; DIO had a new
PID at the immediate post-request check. Real-chip authentication, code
execution, root and physical behavior remain unproved for either model.
