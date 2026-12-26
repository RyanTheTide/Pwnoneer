# AVH-Z9150BT 1.08: ARM RTSP response

Pioneer Australia's [AVH-Z9150BT 1.08 update](https://www.pioneer.com.au/wp-content/uploads/2024/06/18MY_FW-Update_v1_080100_AVH.zip)
is an `AVH18` PRG package, ZIP SHA-256
`082d3bac28b3f9b590f1409a780027ffede1c90f116011d20d4d1441142632ff`.
Its ZIP CRC check passed. The [official update instructions](https://www.pioneer.com.au/wp-content/uploads/2024/06/AVH-Z9150BT-Firmware-Update-Instruction.pdf)
identify AVH-Z9150BT `1.08` and the `AVH18` folder. No vendor firmware is
included in this repository.

## Exact firmware

`AVH18/PLATFORM/PJ180PLT.PRG` is 374,841,148 bytes and contains a
512-byte Pioneer header followed by an Android sparse image. The
[read-only extractor](../experimental/avh19/extract_sparse_prg.py) produced
a 1,073,737,728-byte ext4 image, SHA-256
`d181865325de186933cacfae90baf5e4303ffdd8bc3c2e36b8e9e49c4fa5334d`.
Its stock `build.prop` reports Android 4.2.2, ARMv7, i.MX6 and
`WL_v1.080100`. The stock boot ramdisk has SHA-256
`646d4a7b84935600ab3d3c57a6701294a6e8877b82d5ab0b72a61c4ae5400ac0`;
its `init` binary matches the tested AVH19 stock init by SHA-256.

`DIOPlayer`, `SMARTPHONEPlayer` and `libairplay.so` match the AVH19 1.07
files byte for byte. `libdioserver.so` and `libiosmgr.so` do **not** match;
they have the same exported symbol-name sets as the AVH19 libraries but
distinct internal bytes. The [component and guest hashes](../evidence/avh18-z9150-offline.json)
pin this exact result. It is a separate profile, not an AVH19 alias.

The [exact-binary activation checker](../experimental/avh19/check_activation.py)
also verified ten AVH18 call sites: the resume path reaches
`DIOManager::doInit` and `IAP2Wrapper::init`; its Wi-Fi device-status callback
reaches `onIAP2WifiConnectStatusChanged`, then `startMdnsAndDio`,
`startDIOCertification`, `startAppleDio` and the imported `dioInit`.
It verified the same readiness-byte early return at `0x23faa` as AVH19.
The [call-site record](../evidence/avh18-z9150-offline.json) is static
evidence only; no callback delivery or listener activation was observed.

## ARM/QEMU result

The [full-init guest](../experimental/avh19/full_init_guest.py) used the
unchanged stock `init` binary and a guest-only wrapper. It mounted the
official platform image read-only, with disposable data partitions and
restricted QEMU user networking. Its guest kernel, BusyBox and Binder
module have the same hashes as the [AVH19 setup](../experimental/avh19/README.md).
The run exited normally and reached its monitor. `DataManager`,
`SettingServer`, `mediaserver`, `SMARTPHONEPlayer` and `DIOPlayer` were
alive. Binder checks found both `IOSMgr` and `DIOPlayer`. `SMP_DeviceService`
was absent, and no RTSP port 7000 listener appeared. The only recorded
tombstones were from `surfaceflinger` in this display-less guest.

That baseline proves stock AVH-Z9150BT 1.08 ARM service startup under
isolated guest conditions. It does not prove an iAP2 phone event or a
completed CarPlay session.

## Synthetic guest RTSP response

The `IOSMgr` status/notification offsets used by the guest shim were
checked in the exact AVH18 library, and the iAP2 shim was rebuilt against
its hash-pinned `libiosmgr.so`. With guest-only audio, iAP2-ready, wireless
setup and Bluetooth inputs, stock `DIOPlayer` owned port 7000 and answered
one loopback OPTIONS request with `RTSP/1.0 200 OK`. The platform was
read-only and QEMU exposed no host port. [Exact inputs, hashes and
result](../evidence/avh18-avic18-rtsp-options-guest.json).

This is one offline protocol response. No real phone handshake, UID-0
entry, persistence or physical receiver behavior has been proved. A real
iAP2 connection and exact entry path remain open.

## European Z9100 package identity

Pioneer Europe's [1.08 instructions](https://pioneer-car.eu/uk/asset/software_and_firmware/FIRMWARE_ID_26975/5ca1d683a20ac018f262493a18b1173ce7f10440/update_instructions)
name both AVH-Z9100DAB and AVH-Z9100BT for the
[same European AVH18 update](https://pioneer03.s3.amazonaws.com/firmware/AVH-Z9100BT_DAB_FW_Ver_108.zip).
Its ZIP SHA-256 is
`6aa65f27a3e98d692bc5a4eee55836115ed42a371ccce861ee14727cd33bdb2e`.
The outer ZIP differs from the Australian Z9150BT update, but
[all 23 AVH18 members match by SHA-256](../evidence/avh18-cross-region.json),
including boot and platform PRGs. The European hash-pinned extractor yields
the same stock ramdisk. Thus the measured offline ARM response applies to
this exact update package for the two named models. Neither installed
receiver, its recovery behavior nor a root entry was tested.

Reproduce with the exact official ZIP and the ARM kernel/module setup in
the [AVH19 recipe](../experimental/avh19/README.md):

```sh
python3 experimental/avh19/extract_sparse_prg.py UPDATE.zip platform.img \
  --member AVH18/PLATFORM/PJ180PLT.PRG
python3 experimental/avh19/extract_boot_ramdisk.py UPDATE.zip ramdisk.gz \
  --profile avh18-z9150-1.08
python3 experimental/avh19/full_init_guest.py \
  --profile avh18-z9150-1.08 --ramdisk ramdisk.gz \
  --busybox BUSYBOX_ARM_STATIC --modules MATCHING_ARM_MODULES_KERNEL_DIR \
  --binder binder-ipc7/binder_linux.ko --kernel ARM_KERNEL \
  --platform platform.img --initrd avh18-full.cpio.gz \
  --log avh18-full.log --result avh18-full.json \
  --wait-audio-policy --guest-root-media \
  --guest-ios-status-shim guest-avh18-ios-ready.so \
  --guest-dio-trace-shim guest-dio-listener.so --guest-rtsp-options
```

For the European ZIP, use `--profile avh18-eu-z9100-1.08` with the ramdisk
extractor and guest runner. The platform member name is the same, and its
bytes match the tested Australian platform image.

## Synthetic MFi SETUP controls

With this exact AVH18 platform and ramdisk, a guest-only MFi I2C model
allowed stock AirPlay to return `200` for normal auth and for SETUP with
both 16-byte and 17-byte encrypted keys. [Paired image evidence](../evidence/avh18-avic18-avic19-avic20-setup-guest.json).
The DIO PID stayed the same across each request. This establishes the
accepted network route under synthetic hardware conditions. A separate
[exact AVH18 GDB trace](../evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json)
then recorded `MFiSAP_Decrypt` length `17`, output at `sp+0x50`, and the
byte at `sp+0x60` changing across the network call. A separate
[bounded 160-byte SETUP test](../evidence/avh18-avic18-avic19-avic20-network-canary-guest.json)
changed the stock canary and reached `__stack_chk_fail`. The original
DIO PID was absent at the immediate post-request check. This does not
prove return-address control, code execution, a real-chip session or
receiver hardware behavior.
