# AVIC-Z930DAB 1.06: ARM RTSP response

This is an **offline ARM runtime result**, not a root or installer profile.
Pioneer Australia's [official AVIC-Z930DAB 1.06 update](https://www.pioneer.com.au/wp-content/uploads/2024/06/20MY_FW-Update_v1_060100_AVIC.zip)
has ZIP SHA-256
`e21213eb534f54038b282ba41c836c6dd05f1de7086a8e85a054e9900d45da78`.
The ZIP CRC check passed. No vendor firmware is committed to Pwnoneer.

`AVIC20/PLATFORM/PJ200PLT.PRG` is 451,379,032 bytes. Like the AVH19
platform image, it contains a 512-byte Pioneer header followed by an
Android sparse image. The [read-only extractor](../experimental/avh19/extract_sparse_prg.py)
produced a 1,073,737,728-byte ext4 image, SHA-256
`491f0c1a81002ab047121f8bfe24c2972c731cd603eaacf4ca5c8bc09130b7c7`.
Its `build.prop` reports Android 4.2.2, i.MX6, `KM696`, and the generic
product name `AVIC_W8300`. The exact boot ramdisk SHA-256 is
`80d1b99934482ce8186442b683b8fb36c5d5a08000c3cd6eaac1e15ce679bab0`.

The extracted stock `DIOPlayer`, `libairplay.so`, `libdioserver.so` and
`libiosmgr.so` are **byte-identical** to their AVH-Z9200DAB 1.07
counterparts. `SMARTPHONEPlayer` differs and has SHA-256
`aea66b40181ab56abe546ab72333b1b037be7220bc7677ce96c9311a7821270e`.
The [curated evidence](../evidence/avic20-z930-offline.json) pins all
component hashes.

In a restricted selective ARM/QEMU guest, stock `SMARTPHONEPlayer` and
`DIOPlayer` stayed alive and the latter registered its Binder service.
The baseline [full Android-init guest](../experimental/avh19/full_init_guest.py)
then used the **AVIC20 stock init binary and ramdisk** with the official
platform mounted read-only. In both media-on and guest media-disabled
runs, `DataManager`, `SettingServer`, `SMARTPHONEPlayer` and `DIOPlayer`
were alive. Binder checks found `IOSMgr` and `DIOPlayer`; no RTSP port
7000 listener appeared. The guest did not deliver an iAP2 phone event.
These results do not prove CarPlay negotiation, a vulnerability, UID-0
entry, persistence or physical AVIC-Z930DAB compatibility.

## Synthetic guest RTSP listener

The [AVH19 guest recipe](../experimental/avh19/README.md#guest-only-rtsp-listener-proof)
was also run with this **exact AVIC20 platform and boot ramdisk**. Ten
measured media, DIO, Binder and setting components matched AVH19 by
SHA-256. `SMARTPHONEPlayer` is distinct, so this result was measured on
AVIC20 rather than transferred from AVH19. With explicitly synthetic
guest-only audio, iAP2-ready, wireless setup and Bluetooth inputs, stock
`DIOPlayer` owned a TCP port **7000** listener. [Exact component hashes
and QEMU result](../evidence/avic20-rtsp-listener-guest.json).

A further [exact-image guest run](../evidence/avh19-avic19-avic20-rtsp-options-guest.json)
sent one loopback `OPTIONS` request to stock `DIOPlayer` and received
`RTSP/1.0 200 OK`. The guest logged a DIO tombstone, so this is not a
stable-session result. The 35-member byte match below transfers this
*offline update-image* result to the four listed European AVIC-Zx30
models at 1.06. It does not prove a real iPhone handshake, root entry,
persistence, installed version or physical receiver behavior.

## European AVIC-Zx30 package identity

Pioneer Europe's [1.06 update instructions](https://pioneer-car.eu/uk/asset/software_and_firmware/FIRMWARE_ID_26970/93b2e36964f8ba654ce7385443ee118bedc3e618/update_instructions)
name AVIC-Z630BT, Z730DAB, Z830DAB and Z930DAB (excluding camper
variants) for the [same European AVIC20 ZIP](https://pioneer03.s3.amazonaws.com/firmware/AVIC-Zx30BT_DAB_EU5_FW_VER106.ZIP).
That ZIP has SHA-256
`30839443d09bfdf720f711a5e509cfbac38009727e6fffa258f478d575e7906f`.
It differs as an outer ZIP from the Australian Z930 package, but the
[read-only comparison](../evidence/avic20-cross-region.json) found **all
35 contained files byte-identical by SHA-256**, including boot and
platform PRGs. Thus the measured ARM service and synthetic listener results apply to this
exact European update image for those four listed models. It does not
prove that any particular installed receiver has those bytes or that
its display, navigation and recovery behavior matches the guest.

Reproduce with the exact official ZIP and a matching ARM kernel/module
set. The guest-only Binder module and BusyBox preparation are described
in the [AVH19 recipe](../experimental/avh19/README.md):

```sh
python3 experimental/avh19/extract_sparse_prg.py UPDATE.zip platform.img \
  --member AVIC20/PLATFORM/PJ200PLT.PRG
python3 experimental/avh19/extract_boot_ramdisk.py UPDATE.zip ramdisk.gz \
  --profile avic20-z930-1.06
python3 experimental/avh19/full_init_guest.py \
  --profile avic20-z930-1.06 --ramdisk ramdisk.gz \
  --busybox BUSYBOX_ARM_STATIC --modules MATCHING_ARM_MODULES_KERNEL_DIR \
  --binder binder-ipc7/binder_linux.ko --kernel ARM_KERNEL \
  --platform platform.img --initrd avic20-full.cpio.gz \
  --log avic20-full.log --result avic20-full.json \
  --wait-audio-policy --guest-root-media \
  --guest-ios-status-shim guest-ios-ready.so \
  --guest-dio-trace-shim guest-dio-listener.so --guest-rtsp-options
```

For the European ZIP, use `--profile avic20-eu-zx30-1.06` with the
ramdisk extractor and full-init runner. Its boot and platform members
reproduce the same ramdisk, ext4 and guest-initrd hashes as the tested
Australian package.

Camper variants and other regional builds remain separate candidates.
No AVIC installer profile is published.

## Synthetic MFi SETUP controls

The exact Australian AVIC20 image and ramdisk returned auth `200` and
SETUP `200` for 16-byte and 17-byte encrypted-key plists under guest-only
MFi I2C responses. DIO's PID was unchanged across each request.
[Paired results](../evidence/avh18-avic18-avic19-avic20-setup-guest.json).
The European package identity transfers this offline image result to
the four named non-camper models, without establishing their installed
build or hardware behavior. No network-time AES write, real-chip
authentication, code execution or root was proved by the paired controls.
A separate [exact AVIC20 GDB trace](../evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json)
then recorded `MFiSAP_Decrypt` length `17`, output at `sp+0x50`, and
the byte at `sp+0x60` changing across the network call. A separate
[bounded 160-byte SETUP test](../evidence/avh18-avic18-avic19-avic20-network-canary-guest.json)
changed the stock canary and reached `__stack_chk_fail`; DIO had a new
PID at the immediate post-request check. Real-chip authentication, code
execution and root remain unproved on AVIC20.
