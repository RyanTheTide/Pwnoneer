# AVH19 wireless CarPlay: extracted ARM runtime

This is an **offline bring-up result**, not a root proof or installer profile.
The exact source is Pioneer Australia's [AVH-Z9200DAB 1.07 update](https://www.pioneer.com.au/wp-content/uploads/2024/06/19MY_FW-Update_v1_070100_AVH.zip),
ZIP SHA-256 `da824e57d86763df4ccb15be1c9c60641a0baed3abbc3ef3ed79f3d62f2dfbee`.
Its ZIP CRC check passed. No vendor bytes are committed to Pwnoneer.

## Firmware bytes

`AVH19/PLATFORM/PJ190PLT.PRG` is 374,902,616 bytes. After its 512-byte
Pioneer header it starts with Android sparse-image magic `0xed26ff3a`.
The [read-only extractor](../experimental/avh19/extract_sparse_prg.py)
produced a 1,073,737,728-byte ext4 image, SHA-256
`c5dbb13c86f977584bde91d2ab8cf7387d99f5ea30d42200feb473e876658eac`.
Its `build.prop` reports Android 4.2.2, `armeabi-v7a`, i.MX6 and
`WL_v1.070100`. The extracted `libairplay.so` is a 32-bit ARM ELF,
SHA-256 `47df6cf02e25e2a9fc2917b1b3105a524c90091f5c8f981f890fc898e560c88e`,
with `AirPlay/320.17` and RTSP route strings. The stock process is
`DIOPlayer` (SHA-256
`1c4882209fc64984f435dccdec1eaf0b781d9b6a9d39de4c62a86d31d16aafd2`),
which depends on `libdioserver.so` (SHA-256
`63dac7240c322f88ca5b281304f3686ca44c6d365775dfdb61c0e6e30507ef06`),
which in turn depends on `libairplay.so`.

The stock `BOOT/PJ190BOT.PRG` contains an Android boot image with an ARM
zImage and gzip ramdisk. Its i.MX6 kernel entered ARM kernel code under
QEMU's SABRE Lite model but did not reach observable Android userspace in
that bounded check. That attempt is not counted as a successful stock boot.

## Selective ARM guest

The [guest builder and runner](../experimental/avh19/README.md) use a
generic ARM kernel, a matching **Binder IPC protocol 7** module, ARM static
BusyBox and the official ext4 image mounted read-only. The network is
restricted to QEMU's user-mode network. In a bounded run, the guest
mounted the image; stock `servicemanager`, `connectmanager` and `DIOPlayer`
were alive; `/proc/<DIOPlayer pid>/maps` showed both stock
`libdioserver.so` and `libairplay.so`. DIOPlayer was sleeping when checked.
No RTSP port 7000 listener appeared. [Curated result and exact input
hashes](../evidence/avh19-offline.json).

The guest was rerun with a freshly compiled protocol-7 Binder module from
hash-pinned upstream Linux source and Ubuntu's public ARM static BusyBox.
That rebuild produced the same Binder `.text` SHA-256 as the earlier test
module and reproduced the DIOPlayer/`libairplay.so` memory-map result.

This proves that extracted AVH19 ARM CarPlay code **loads in a guest**.
It does not prove a CarPlay handshake, a vulnerability, UID-0 command
execution, persistence or hardware compatibility. A full Android service
stack and receiver-specific activation path remain to be modeled before
an entry test can be interpreted.

The [independent AVH/AVIC firmware project](https://github.com/LennartF22/pioneer-firmware)
documents this PRG generation and related regional AVH19 models, including
AVH-W4500NEX and AVH-Z9250BT. Their installed binary identities have not
been measured here, so only the exact AVH-Z9200DAB 1.07 package has this
extraction and runtime evidence.
