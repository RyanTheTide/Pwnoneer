# AVH19 read-only ARM guest

This recipe checks whether stock AVH19 CarPlay code can load in an isolated
ARM guest. It does not install anything on a receiver or demonstrate root.
Use the [official AVH-Z9200DAB 1.07 ZIP](https://www.pioneer.com.au/wp-content/uploads/2024/06/19MY_FW-Update_v1_070100_AVH.zip).
Do not place that ZIP or extracted vendor files in this repository.

1. Extract its sparse platform image:

   ```sh
   python3 experimental/avh19/extract_sparse_prg.py UPDATE.zip platform.img
   ```

   The tested `platform.img` is 1,073,737,728 bytes, SHA-256
   `c5dbb13c86f977584bde91d2ab8cf7387d99f5ea30d42200feb473e876658eac`.

   To verify the stock activation path without booting the guest, dump the
   library read-only and run the exact-binary call checker:

   ```sh
   debugfs -R 'dump /lib/libdioserver.so libdioserver.so' platform.img
   debugfs -R 'dump /bin/SMARTPHONEPlayer SMARTPHONEPlayer' platform.img
   python3 experimental/avh19/check_activation.py libdioserver.so \
     --smartphone-player SMARTPHONEPlayer
   ```

   This checks the stock iAP2 callback path, readiness gate, and `dioInit`
   call. It does not establish that the path ran in QEMU.
   For the AVH18/Z9150 image, add `--profile avh18-z9150-1.08` and use its
   own extracted `libdioserver.so` and `SMARTPHONEPlayer`. The exact
   AVIC18/Z910/Z710 package has those same two binary hashes.

2. Supply a generic ARM kernel with its matching ARM modules, a static ARM
   BusyBox, and a Binder module built for **IPC protocol 7**. The tested
   kernel was Debian `6.1.0-50-armmp`, SHA-256
   `1ae18b60e4720ef744afac6fb51d18a1cd377521072dab55772c2fc09ed290d4`.
   The tested BusyBox came from [Ubuntu's armhf static package](https://ports.ubuntu.com/ubuntu-ports/pool/main/b/busybox/busybox-static_1.37.0-7ubuntu1_armhf.deb),
   binary SHA-256
   `911941f13fd42957875c1bf3d249346b1f08e981df84a2a66c51364149cdf0e0`.
   Kernel and modules must have the same `vermagic`.

   Debian's stock Binder module uses protocol 8 and did **not** start this
   Android 4.2.2 service stack. Prepare a protocol-7 module from
   [Linux 6.1.176 source](https://github.com/gregkh/linux/tree/v6.1.176/drivers/android),
   then compile it against the matching Debian ARM kernel headers:

   ```sh
   python3 experimental/avh19/prepare_binder_ipc7.py binder-ipc7
   make -C MATCHING_ARM_KERNEL_HEADERS M="$PWD/binder-ipc7" ARCH=arm \
     CROSS_COMPILE=arm-linux-gnueabihf- modules
   ```

   The preparation script pins upstream file hashes, enables
   `BINDER_IPC_32BIT`, and renames the allocator's duplicate module
   parameter to `alloc_debug_mask`. The freshly built test module has
   SHA-256 `95a947eb8f60684d2212e5b9a36761740d0fa18b0f19026a074db7d1da2271e9`.
   Its `.text` SHA-256
   `f93e6812f0a1a4289773bebd2ea01991757ba96bbb1c1b8009947e1bdedec957`
   matches the prior successful build, although whole-module hashes differ
   with build paths/debug data. This module is for the **guest only**.

3. Build and run the minimal guest:

   ```sh
   python3 experimental/avh19/build_selective_guest.py \
     --busybox BUSYBOX_ARM_STATIC --modules MATCHING_ARM_MODULES_KERNEL_DIR \
     --binder-legacy binder-ipc7/binder_linux.ko --output avh19-guest.cpio.gz

   python3 experimental/avh19/run_selective_guest.py \
     --kernel ARM_KERNEL --initrd avh19-guest.cpio.gz \
     --platform platform.img --log avh19-guest.log \
     --result avh19-result.json
   ```

   The guest mounts `platform.img` **read-only**. QEMU user networking uses
   `restrict=on` and exposes no host port. The runner is bounded to 60
   seconds. The tested result had a live stock `DIOPlayer` process with
   `libdioserver.so` and `libairplay.so` in its memory maps. No RTSP port
   7000 listener was observed. See [the evidence](../../evidence/avh19-offline.json)
   and [limits](../../docs/avh19-offline.md).

   Add `--smartphone` to the builder to also start stock
   `SMARTPHONEPlayer`. That process and `libiosmgr.so` loaded in the
   tested guest, but its `SMP_DeviceService` did not register and no RTSP
   listener appeared. `--platform-deps` additionally starts stock
   `DataManager` and `SettingServer` with temporary `/data`, `/extdata`
   and `/cache`; both still exited with code 139 in the minimal guest.
   Those options stay offline and read-only.

The separate [Pioneer AVH/AVIC firmware project](https://github.com/LennartF22/pioneer-firmware)
documents this PRG package generation. Pwnoneer's AVH19 guest run is pinned
to the official AVH-Z9200DAB 1.07 package; all 23 AVH19 members in the
official AVH-Z9250BT 1.07 package match it by SHA-256.

## Full Android-init variant

Extract the exact boot ramdisk from the same 1.07 update:

```sh
python3 experimental/avh19/extract_boot_ramdisk.py UPDATE.zip ramdisk.gz
```

The [full-init runner](full_init_guest.py) checks its SHA-256, creates a
guest-only initramfs and disposable data partitions, starts the stock
Android init binary and probes the stock service names. Supply the same
kernel, BusyBox, modules, Binder module and read-only platform image used
above:

```sh
python3 experimental/avh19/full_init_guest.py \
  --ramdisk ramdisk.gz --busybox BUSYBOX_ARM_STATIC \
  --modules MATCHING_ARM_MODULES_KERNEL_DIR \
  --binder binder-ipc7/binder_linux.ko --kernel ARM_KERNEL \
  --platform platform.img --initrd avh19-full.cpio.gz \
  --log avh19-full.log --result avh19-full.json
```

Both commands default to the exact `avh19-z9200-1.07` profile. For the
official [AVIC-Z930DAB 1.06 image](../../docs/avic20-offline.md), use
`--profile avic20-z930-1.06` on the ramdisk extractor and full-init
runner, and pass `--member AVIC20/PLATFORM/PJ200PLT.PRG` to the sparse
platform extractor. The AVIC profile pins its distinct ZIP, ramdisk,
stock init and platform hashes.
The European four-model AVIC-Zx30 package uses
`--profile avic20-eu-zx30-1.06`; its 35 ZIP members are byte-identical
to the Australian AVIC20 package by SHA-256. Camper variants are excluded.
For the distinct [AVH-Z9150BT 1.08 AVH18 image](../../docs/avh18-offline.md),
use `--profile avh18-z9150-1.08` on both commands and
`--member AVH18/PLATFORM/PJ180PLT.PRG` on the sparse extractor. That
exact profile has its own successful full-init ARM service run.
The European AVH-Z9100DAB/Z9100BT 1.08 ZIP uses
`--profile avh18-eu-z9100-1.08`; all 23 AVH18 members match the tested
Australian package by SHA-256.
For the [shared AVIC-Z910DAB/Z710DAB 1.06 AVIC18 image](../../docs/avic18-offline.md),
use `--profile avic18-z910-z710-1.06` on both commands and
`--member AVIC18/PLATFORM/PJ180PLT.PRG` on the sparse extractor. This
distinct platform also has its own full-init ARM service run.
For the [shared AVIC-Z920DAB/Z720DAB 1.07 AVIC19 image](../../docs/avic19-offline.md),
use `--profile avic19-z920-z720-1.07` on both commands and
`--member AVIC19/PLATFORM/PJ190PLT.PRG` on the sparse extractor. This
distinct platform has its own full-init ARM service run too.

`--disable-media` is an optional guest diagnostic. The stock init binary
is left intact; its guest scripts are adapted for QEMU's block devices
and trigger Pioneer source properties. Both tested variants kept
`IOSMgr` and `DIOPlayer` registered, while the separate
`SMP_DeviceService` and RTSP listener remained absent. See
[the measured limits](../../docs/avh19-offline.md).

## Guest-only synthetic iAP2 status gate

This diagnostic is pinned to the byte-identical AVH-Z9200DAB/Z9250BT
AVH19 1.07 binaries. It does not run on a receiver or implement an entry
path. Extract the two stock Android libraries from the exact platform
image, then build an ARM soft-float, SysV-hash shim with a cross compiler:

```sh
debugfs -R 'dump /lib/libc.so libc.so' platform.img
debugfs -R 'dump /lib/libiosmgr.so libiosmgr.so' platform.img
python3 experimental/avh19/build_guest_ios_status_shim.py \
  --compiler ARM_CROSS_GCC --bionic-libc libc.so \
  --libiosmgr libiosmgr.so --output guest-ios-status-shim.so
```

The builder checks both stock library SHA-256 hashes and verifies the
guest library's ELF dependencies. Run the full-init command above with
`--disable-media --guest-ios-status-shim guest-ios-status-shim.so` and
the `avh19-z9200-1.07` or `avh19-z9250-1.07` profile. The runner copies
the shim only into its disposable guest initramfs and records whether it
loaded, found stock `IOSMgr`, found the DIO client slot and returned from
the synthetic status call. Its [measured result](../../evidence/avh19-ios-guest-gate.json)
found the manager and returned from the status call, but the DIO client
slot was empty and no RTSP listener appeared. Callback delivery remains
unproved.

To trace the other side of the lifecycle, extract the exact stock
`libdl.so` and build the guest-only DIO call/return shim:

```sh
debugfs -R 'dump /lib/libdl.so libdl.so' platform.img
python3 experimental/avh19/build_guest_dio_trace_shim.py \
  --compiler ARM_CROSS_GCC --bionic-libc libc.so \
  --bionic-libdl libdl.so --output guest-dio-instantiate-trace.so
```

Run the same full-init command with `--disable-media` and
`--guest-dio-trace-shim guest-dio-instantiate-trace.so`. The
[measured trace](../../evidence/avh19-dio-guest-gate.json) entered and
resolved the stock `DIOService::instantiate`, but observed no return
before the monitor, despite the DIO Binder name being registered.
This remains a guest lifecycle diagnostic, not an entry or receiver test.

To pass the guest audio dependency, rebuild the DIO shim with the
guest-only `AudioTrack::mute` stub by adding `--stub-audio-mute` to its
builder command and choosing a new output file. Then run the full-init
command with both shim paths and these flags:

```sh
--wait-audio-policy --guest-root-media \
--guest-ios-status-shim guest-ios-status-shim.so \
--guest-dio-trace-shim guest-dio-audio-shim.so
```

`--guest-root-media` disables the stock media service's automatic start
**inside the disposable initramfs**, launches the stock `mediaserver`
there as guest root, and waits for `media.audio_policy` before requesting
DIO. In [two measured runs](../../evidence/avh19-audio-guest-gate.json),
stock DIO instantiate returned, the audio stub was called, and the DIO
client slot was present when the synthetic status returned. No DIO
callback or RTSP listener was observed. These are guest setup controls;
they are not installer options and do not change any receiver.

## Guest-only RTSP listener proof

The final [AVH19 guest evidence](../../evidence/avh19-rtsp-listener-guest.json)
adds an authenticated-state bit, wireless setup response and synthetic
Bluetooth address to the disposable QEMU guest. Build the two shims from
the exact libraries extracted above:

```sh
python3 experimental/avh19/build_guest_ios_status_shim.py \
  --compiler ARM_CROSS_GCC --bionic-libc libc.so \
  --libiosmgr libiosmgr.so --mark-carplay-ready \
  --output guest-ios-ready.so
python3 experimental/avh19/build_guest_dio_trace_shim.py \
  --compiler ARM_CROSS_GCC --bionic-libc libc.so --bionic-libdl libdl.so \
  --stub-audio-mute --stub-smartphone-setup --seed-bt-address \
  --output guest-dio-listener.so
```

Run the full-init command above with the exact `avh19-z9200-1.07` profile
and these options (omit `--disable-media`):

```sh
--wait-audio-policy --guest-root-media \
--guest-ios-status-shim guest-ios-ready.so \
--guest-dio-trace-shim guest-dio-listener.so
```

The `--guest-root-media` option starts stock `mediaserver` as root **inside
QEMU** after disabling its automatic guest start. The shims run only in the
guest processes; the official `/system` image is read-only. QEMU uses
`restrict=on` and exposes no host port. Three bounded runs observed IPv4
and IPv6 TCP listeners on port 7000, and `/proc` socket inodes identified
`DIOPlayer` as their owner. The byte-identical AVH-Z9250BT 1.07 package
has the same offline result by exact firmware identity. This is a local
listener proof, not a phone handshake, vulnerability, root or hardware
proof.

The same guest-only options also produced stock `DIOPlayer` port 7000
listeners with the exact AVIC19 and AVIC20 platforms and their own boot
ramdisks. Their ten measured DIO, media and setting components match
AVH19 byte for byte. AVIC19 `SMARTPHONEPlayer` matches too; AVIC20's
`SMARTPHONEPlayer` differs and was run independently. Use profiles
`avic19-z920-z720-1.07` and `avic20-z930-1.06`, respectively, with the
matching official images. The separate [AVIC19](../../evidence/avic19-rtsp-listener-guest.json)
and [AVIC20](../../evidence/avic20-rtsp-listener-guest.json) records pin
each image, guest and result.

Add `--guest-rtsp-options` to the full-init command above to send one
harmless `OPTIONS` request to `127.0.0.1:7000` inside the same restricted
guest. The runner requires both lifecycle shims and `--guest-root-media`.
The [three exact-image responses](../../evidence/avh19-avic19-avic20-rtsp-options-guest.json)
were `RTSP/1.0 200 OK` from stock `DIOPlayer`. The AVIC runs also recorded
`DIOPlayer` tombstones, so these results do not show a stable CarPlay
session. No phone handshake, vulnerability, root or hardware proof follows
from this one request.

## Older AVH18 and AVIC18 exact profiles

The [AVH18/AVIC18 evidence](../../evidence/avh18-avic18-rtsp-options-guest.json)
uses their own stock platform images and ramdisks. Their `libiosmgr.so`
and `libdioserver.so` differ from AVH19. The relevant `IOSMgr` status,
client and notification offsets were checked in those exact libraries;
the guest-only iAP2 shim is built with its `avh18-avic18` profile:

```sh
python3 experimental/avh19/build_guest_ios_status_shim.py \
  --compiler ARM_CROSS_GCC --bionic-libc AVH18_LIBC_SO \
  --libiosmgr AVH18_LIBIOSMGR_SO --profile avh18-avic18 \
  --mark-carplay-ready --output guest-avh18-ios-ready.so
```

Run `full_init_guest.py` with either `avh18-z9150-1.08` or
`avic18-z910-z710-1.06`, the matching stock image/ramdisk, the built iAP2
shim, and the shared guest DIO shim. Pass the same audio options and
`--guest-rtsp-options` as above. Each exact image produced a stock
`DIOPlayer`-owned port 7000 listener and `RTSP/1.0 200 OK` to the one
loopback request. Their regional package siblings inherit only this
offline image result by exact update-byte identity. No real phone session,
entry or hardware result was measured.

## Direct AirPlay AES boundary probe

The [static checker](check_airplay_aes_boundary.py) pins the stock
`libairplay.so` SHA-256 and verifies the encrypted-key length and stack
output call sites. Build the separate guest-only probe from that exact
library:

```sh
python3 experimental/avh19/check_airplay_aes_boundary.py LIBAIRPLAY_SO
python3 experimental/avh19/build_guest_aes_boundary_probe.py \
  --compiler ARM_CROSS_GCC --libc LIBC_SO \
  --libairplay LIBAIRPLAY_SO --output guest-aes-boundary-probe.so
```

Run the normal full-init command with the exact `avh19-z9200-1.07` profile,
adding `--guest-aes-boundary-probe guest-aes-boundary-probe.so`. Do not pass
the guest lifecycle shims with this direct probe. It calls stock
`AES_CTR_Init` and `MFiSAP_Decrypt` with a synthetic MFi state and checks
an output buffer followed by a guard. The [measured result](../../evidence/avh19-airplay-aes-boundary-guest.json)
shows the guard intact at length 16, its first byte changed at length 17,
and changed again at length 32. This is a direct library call in QEMU;
there is no RTSP request, MFi chip or code-execution proof in this run.

## Normal auth-setup control and MFi gate

The [AVH19 guest control](../../evidence/avh19-auth-setup-mfi-gate-guest.json)
uses a static ARM socket client to send one normal 33-byte `/auth-setup`
body, without an oversized key. Build it using an ARM glibc cross compiler
and matching static sysroot:

```sh
python3 experimental/avh19/build_guest_rtsp_auth_client.py \
  --compiler ARM_CROSS_GCC --sysroot ARM_GLIBC_SYSROOT \
  --output guest-rtsp-auth-client
```

Build the guest DIO trace shim with `--stub-audio-mute`,
`--stub-smartphone-setup`, `--seed-bt-address` and `--trace-mfi-open`.
Use the AVH19 full-init profile, both lifecycle shims, the audio-policy
wait and guest-root-media options, then add
`--guest-auth-setup-client guest-rtsp-auth-client`. The stock listener
returned `403 Forbidden`. The guest trace recorded an attempted open of
`/dev/i2c-1` after that request and confirmed the device was absent in
QEMU. The exact MFi code uses this device for signing/certificate access.
This proves a normal network request reached the hardware dependency;
the guest did not complete authentication or deliver SETUP to the AES
boundary.

## Synthetic MFi I2C and bounded SETUP controls

The [separate guest result](../../evidence/avh19-synthetic-mfi-setup-guest.json)
uses `--model-mfi-i2c` instead of `--trace-mfi-open` when building the DIO
shim. The fake device answers only the small signing and certificate I2C
commands inside DIOPlayer; the stock AirPlay parser and AES code remain
from the read-only platform image.

Generate one normal and one one-byte-long plist, then build the static
client that sends auth and SETUP on the same TCP connection:

```sh
python3 experimental/avh19/make_guest_setup_plist.py \
  --key-length 16 --output setup-16.bplist
python3 experimental/avh19/make_guest_setup_plist.py \
  --key-length 17 --output setup-17.bplist
python3 experimental/avh19/build_guest_rtsp_auth_client.py \
  --compiler ARM_CROSS_GCC --sysroot ARM_GLIBC_SYSROOT \
  --setup-client --output guest-rtsp-setup-client
```

Run the exact AVH19 full-init profile separately for each plist with
the guest iAP2 and MFi-model DIO shims, `--wait-audio-policy`,
`--guest-root-media`, `--guest-auth-setup-client guest-rtsp-setup-client`,
and `--guest-setup-plist setup-16.bplist` or `setup-17.bplist`. Both runs
returned `200` for auth and SETUP. This is a synthetic MFi model, not a
real accessory authentication result.

## Exact guest network-to-stack trace

The [GDB evidence](../../evidence/avh19-network-aes-stack-write-guest.json)
uses the same controls, plus guest-only `gdbserver` on QEMU's second
serial port. Generate a breakpoint script for the exact stock
`libairplay.so`, with a unique local Unix socket path per run:

```sh
python3 experimental/avh19/make_setup_gdb_script.py \
  --libairplay LIBAIRPLAY_SO --socket LOCAL_GDB_SOCKET \
  --output setup-trace.gdb
```

Run the AVH19 full-init command with its usual measured lifecycle inputs,
the synthetic MFi shim, `--guest-auth-setup-client`, one
`--guest-setup-plist`, and `--guest-gdbserver ARM_GDBSERVER`,
`--guest-gdb-lib-dir MATCHING_ARM_GLIBC_LIBS`,
`--guest-gdb-socket LOCAL_GDB_SOCKET`. The
[`run_setup_gdb_trace.py`](run_setup_gdb_trace.py) wrapper takes that
full command after `--`; it waits for the guest's GDB-ready message and
runs the generated script. The script stops immediately before and after
the stock call at `libairplay.so` offsets `0x77f8c` and `0x77f90`, reads
the byte at output+16, and detaches. It does not write firmware files.

In the 16-byte control the byte at `sp+0x60` stayed `0x00`; with the
17-byte key it changed from `0x00` to `0xd6`. The output pointer was
`sp+0x50` both times. This is a network-driven one-byte stack write in
the isolated guest under synthetic MFi I2C responses. It does not prove
real-chip authentication, return-address control, code execution, root
or behavior on a physical receiver.

For the [separate canary-boundary run](../../evidence/avh19-network-canary-abort-guest.json),
generate `--key-length 160 --canary-boundary` with
`make_guest_setup_plist.py` and pass `--watch-canary` to
`make_setup_gdb_script.py`. The guest runner accepts this size only when
the debugger is attached. The exact stock handler stores its canary at
`sp+0xec`; the output starts at `sp+0x50`, so 160 bytes cover the four
canary bytes. GDB observed them change and reached the stock
`__stack_chk_fail` call. SETUP returned no response and DIOPlayer
restarted in QEMU. The debugger's attempted detach returned an error
because the original process had exited. This is a guest-only detected
crash, not return-address control, code execution or a physical test.

The [four other exact-image control pairs](../../evidence/avh18-avic18-avic19-avic20-setup-guest.json)
reuse the bounded 16/17-byte plists and synthetic MFi I2C model with
their own profile, stock platform and ramdisk. AVH18/AVIC18 require the
hash-pinned `avh18-avic18` IOSMgr shim. All eight runs returned `200`
for auth and SETUP. AVH19 has the original before/after network
stack-write trace and canary-failure result.
The [four separate GDB follow-ups](../../evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json)
now pin length `17`, output at `sp+0x50` and a changed byte at `sp+0x60`
in each remaining exact image. Their debugger runs use the same
`make_setup_gdb_script.py` and `run_setup_gdb_trace.py` tools, with the
matching profile/platform/ramdisk and a unique socket. A
[separate 160-byte run in each of those four exact images](../../evidence/avh18-avic18-avic19-avic20-network-canary-guest.json)
changed the canary and hit the stock `__stack_chk_fail` call. The
immediate DIO PID check found replacements for AVIC18 and AVIC20 and
no PID for AVH18 and AVIC19. These are guest-only detected crashes;
no real-chip, code-execution or physical result is claimed.
