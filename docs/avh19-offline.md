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
execution, persistence or hardware compatibility.

## Activation gate in the stock ARM service

The [exact-binary call checker](../experimental/avh19/check_activation.py)
verifies ten Thumb call sites in the extracted `libdioserver.so` above.
With the matching `SMARTPHONEPlayer` binary supplied, it also verifies its
call to `IOSMgr::initInstance` at `0x2bfc`. `IAP2Wrapper::init` constructs
an `IOSDeviceIF` client, and its `onDeviceStatus` callback routes Wi-Fi
mode/status `2/1` to `onIAP2WifiConnectStatusChanged`, or mode/status
`0/1` to the wired callback.
The `IAP2Wrapper::init` call is itself reached from `DIOManager::doInit`,
which the stock `onResume` method calls. A registered DIO Binder name does
not prove that this resume path has completed.
Both `DIOManager::onIAP2ConnectStatusChanged` (wired, call at `0x2d968`)
and `onIAP2WifiConnectStatusChanged` (wireless, `0x2eb62`) call
`startMdnsAndDio` at `0x2cdac`. That calls `startDIOCertification` at
`0x23f84`, which can call `DIOAirPlayClient::startAppleDio` at `0x3b8a0`.
That function calls the imported `dioInit` at `0x21314`. The certification
function first checks a readiness byte at `0x23faa` and returns early when
it is zero. `startDIOCertification` also checks its stored AirPlay-client
pointer before the call. The Wi-Fi callback sets its establishment state
to `2` before calling `startMdnsAndDio`.

This explains why a guest that merely launches `DIOPlayer` is insufficient
to expect an RTSP listener. The next guest gate is a stock iAP2 connection
event with its supporting services and readiness state, followed by an
observed `dioInit`/listener result. The call checker establishes static
reachability only; it does not simulate an iPhone or prove the branch ran.

The guest's optional `--smartphone` mode now starts stock
`SMARTPHONEPlayer` before `DIOPlayer`. In a bounded ARM/QEMU run, both
processes stayed alive and the former mapped stock `libiosmgr.so`.
`DIOPlayer` registered its Binder service; `SMP_DeviceService` did not,
and no RTSP listener appeared. An optional `--platform-deps` run also
started stock `DataManager` and `SettingServer` with temporary `/data`,
`/extdata` and `/cache` filesystems verified mounted; both exited with code
139 in this minimal guest. The extracted stock
`init.jupiter.rc` (SHA-256
`272e0637caeddd8bac38a943442124626a2f20038ce9bec1e628beef31b9a6b6`)
starts `sysd`, `SysCtrlManager` and `connectmanager` as common services;
it launches `DataManager` and `SettingServer` after the initialization
property reaches `1` or `2`, and starts the phone and DIO players through
separate source properties. The selective guest does not reproduce that
full Android init sequence or its device sockets. These exits are guest
environment limits, not identified product vulnerabilities.
[Hashes and results](../evidence/avh19-offline.json).

The remaining guest work is to model the iAP2 event and service state before
an entry test can be interpreted.

## Stock Android-init guest

The [full-init guest recipe](../experimental/avh19/full_init_guest.py)
loads the stock ARM `init` from the exact 1.07 boot ramdisk. Guest-only
scripts pre-mount the official `/system` image **read-only** plus three
disposable ext4 partitions, redirect the stock `ueventd` and `watchdogd`
links to that unchanged init binary, and ask the stock property triggers
to start the phone and DIO services. Network egress is restricted to
QEMU user mode. The guest archive normalizes ownership to `1000:1000`
for reproducible bytes; that is guest metadata, not the stock boot image.
Vendor files stay outside the repository.

Two bounded runs completed normally. In both, `DataManager`,
`SettingServer`, `SMARTPHONEPlayer` and `DIOPlayer` were alive, and Binder
name checks found both `IOSMgr` and `DIOPlayer`. `IOSMgr` is registered
by `IOSMgr::initInstance` in the stock phone library. This is stronger ARM
evidence than the selective guest: the stock init and both sides of the
iAP2/DIO service pair ran. `SMP_DeviceService` was not found and no RTSP
port 7000 listener appeared.
One run used a guest-only media-daemon disable switch; the control left
that service enabled. Neither had `mediaserver` alive at the final
snapshot, so these runs do **not** establish that disabling it is required.
[Exact hashes and outcomes](../evidence/avh19-offline.json).

During an earlier manual full-init run, a `DIOPlayer` tombstone showed a
null fault in `AudioTrack::mute` while constructing `AirPlayAVClient`.
The reproducible media-enabled control did not repeat that fault. It is
treated as a guest audio-path failure to investigate, not a receiver
vulnerability or a proved cause of the missing listener. The next gate
remains the stock iAP2 connection event and its callback delivery.

## Synthetic iAP2 status guest diagnostic

The [guest-only probe](../experimental/avh19/guest_ios_status_shim.c) is
linked against the hash-pinned stock Android `libc.so` and `libiosmgr.so`.
In an isolated ARM/QEMU run, it loaded into `SMARTPHONEPlayer` and called
the exact stock `IOSMgr::setDeviceStatus` with synthetic Wi-Fi mode/status
`2/1`. The manager existed and the status call returned. At the instant
of that call, the client slot used for DIO was empty. Both stock Binder
service names remained registered, but no DIO callback or RTSP listener
was observed. The [run and exact hashes](../evidence/avh19-ios-guest-gate.json)
show these separate outcomes. The client-slot inspection is pinned to this
exact `libiosmgr.so` build; it is not a generic Android ABI claim.

This result narrows the guest's next gate to DIO's resume/`doInit` lifecycle
and `IOSDeviceIF` client registration before a status event. The probe does
not simulate iAP2 negotiation, establish CarPlay, or prove a root entry.

A separate [guest-only call/return trace](../experimental/avh19/guest_dio_instantiate_trace.c)
intercepted `DIOService::instantiate` in `DIOPlayer` and resolved its
original implementation by an explicit stock-library handle. It logged
entry and resolution, but no return before the guest monitor. The DIO
Binder name was registered while this call was still in progress.
The [hash-pinned result](../evidence/avh19-dio-guest-gate.json) therefore
separates Binder registration from completed DIO manager setup. It does
not identify the internal wait or prove that a physical receiver stalls.
An isolated debugger snapshot located the wait in Binder's lookup for
`media.audio_policy`. In a media-enabled guest, that service sometimes
registered; in other runs, init reported `Permission denied` when starting
`mediaserver`. These are guest-environment behaviors, not receiver findings.

The [next guest-only experiment](../evidence/avh19-audio-guest-gate.json)
disabled automatic `mediaserver` startup, launched the stock media server
as guest root, and waited until `media.audio_policy` registered before
starting DIO. A second guest shim returned success from the failing
`AudioTrack::mute` call without changing the stock library on disk.
In **two runs with the same guest initramfs**, stock
`DIOService::instantiate` returned, and the DIO client slot was present
when the synthetic `IOSMgr` Wi-Fi status call returned. Both Binder
services stayed registered. No RTSP listener appeared in those runs.
At that stage, callback delivery and its setting/readiness checks were
still open. This did not prove a real CarPlay session, root entry, or
physical hardware behavior.

## Stock RTSP listener with synthetic guest inputs

The [reproducible ARM guest recipe](../experimental/avh19/README.md#guest-only-synthetic-iap2-status-gate)
then supplied three additional **guest-only** conditions: the stock
`IOSMgr` CarPlay-ready bit, smartphone setup type `2` at DIO's setting
getter, and a synthetic Bluetooth address in the DIO manager. These
were needed in this display-less, phone-less QEMU environment. The stock
AVH19 platform image remained mounted read-only; no vendor binary on disk
was patched.

The exact-binary debugger trace reached `IAP2Wrapper::onDeviceStatus`
with Wi-Fi mode/status `2/1`. With the stock guest setting type `0`,
`isDioSettingValid(2)` returned `0`. With the guest getter returning
type `2`, it returned `1`; `startMdnsAndDio` and
`startDIOCertification` ran, with certification readiness byte `1`.
`startAppleDio` was reached, but waited in `DIOManager::waitForBt`
while the guest Bluetooth address was empty. The synthetic address
removed that guest wait.

In [three bounded runs built from the public sources](../evidence/avh19-rtsp-listener-guest.json),
the extracted stock `DIOPlayer` opened IPv4 and IPv6 TCP listeners on
port **7000**. A separate `/proc` socket-inode check matched both listener
inodes to `DIOPlayer` file descriptors. QEMU networking was restricted
and exposed no host port. These runs prove the firmware-derived local
RTSP listener can start with the specified synthetic guest inputs.

A further [exact-image ARM guest run](../evidence/avh19-avic19-avic20-rtsp-options-guest.json)
sent one harmless loopback `OPTIONS` request to that stock listener and
received `RTSP/1.0 200 OK`, with `Server: AirTunes/320.17` and a `Public`
method list. This proves one stock RTSP request/response in the guest.
It does **not** prove a real iPhone/iAP2 handshake, an entry vulnerability,
UID-0 execution, persistence or behavior on a physical receiver. A real
session and an exact-binary entry test remain open.

## AirPlay encrypted-key length lead

The exact stock `libairplay.so` has a SETUP path where the length returned
for encrypted-key data is passed to `MFiSAP_Decrypt`, with output pointed
at a 16-byte stack region. The encryption-type value is checked for `16`,
but no key-data length check appears before that call. The decrypt wrapper
forwards the length to `AES_CTR_Update`. A [hash-pinned static
checker](../experimental/avh19/check_airplay_aes_boundary.py) records the
instruction sites.

An [isolated ARM guest probe](../evidence/avh19-airplay-aes-boundary-guest.json)
called those stock crypto functions directly with a synthetic MFi state:
length `16` left an adjacent guard intact; length `17` changed its first
byte; length `32` changed the guard. The same `libairplay.so` bytes occur
in all five extracted AVH18/19 and AVIC18/19/20 images. This proves an
output-length boundary in that library, without proving that a network
request can reach it on any of those receivers. The handler includes a
stack canary, and no code execution was obtained.

[Apple's SDK advisory](https://support.apple.com/en-us/122403) and
[Oligo's CarPlay research](https://www.oligo.security/blog/pwn-my-ride-exploring-the-carplay-attack-surface)
make CVE-2025-24132 relevant prior art; an [independent crash
PoC](https://github.com/TheGamingGallifreyan/LiberationPlay-CVE-2025-24132-AirBourne-Crash-POC)
describes the same oversized-key shape. Those sources do not establish
the exact patch delta or physical vulnerability of these Pioneer builds.

A [normal 33-byte `/auth-setup` control](../evidence/avh19-auth-setup-mfi-gate-guest.json)
sent through a binary-safe ARM socket client reached the stock listener
in the exact AVH19 guest. The receiver returned `403 Forbidden`; a
guest-only trace recorded a failed open of `/dev/i2c-1` after the request,
and that device was absent in QEMU. The exact MFi signing/certificate
functions use this I2C device. This places the current guest gate at MFi
hardware authentication; it does not establish a successful auth session
or reach the encrypted-key SETUP path in that control run.

A separate [guest-only MFi I2C model](../evidence/avh19-synthetic-mfi-setup-guest.json)
then answered the stock signing commands. Normal `/auth-setup` returned
`200`; on the **same TCP connection**, stock AirPlay returned `200` to a
SETUP plist with a 16-byte encrypted key. A second exact run changed only
that key length to 17 bytes and also returned `200`. This proves the
bounded overlong request reaches an accepting SETUP route under synthetic
authentication. It does not prove a real MFi chip would accept the session
or that a real receiver would behave the same way.

An [exact guest GDB comparison](../evidence/avh19-network-aes-stack-write-guest.json)
now pins the missing call. At the stock `MFiSAP_Decrypt` call site, the
output pointer was `sp+0x50` in both runs. With a 16-byte key, the byte at
`sp+0x60` remained `0x00` before and after the call. With a 17-byte key,
that byte changed from `0x00` to `0xd6` across the call. Both requests
returned SETUP `200`. This proves a **network-driven one-byte stack write beyond the
16-byte local output** in the AVH19 image under synthetic MFi responses.

The exact handler places its four-byte canary at `sp+0xec`, 156 bytes
beyond the decrypt output pointer. A [single 160-byte guest-only
request](../evidence/avh19-network-canary-abort-guest.json) changed all
four canary bytes. GDB then hit that handler's stock `__stack_chk_fail`
call. SETUP received no response, and the guest's DIOPlayer PID changed
from 909 to 2810 after the request. This confirms a detected process
failure and restart under synthetic MFi responses. Return-address
control, code execution, real-chip behavior and physical recovery remain
unproved.

Pioneer's [AVH-Z9250BT 1.07 update](https://pioneercarentertainment.com/wp-content/uploads/2025/01/Firmware-update-for-AVH-Z9250BT-Ver1.07.zip)
has a different outer ZIP hash, `a14b43d0a015b5a403532334afaecf86da3509cda3f90a0b0d12a49a948fcfb7`,
and stores its `AVH19/` folder under a model-specific prefix. After normalizing
that prefix, **all 23 AVH19 members match the Z9200DAB update by SHA-256**.
The [complete comparison](../evidence/avh19-cross-region.json) and
[read-only comparator](../experimental/compare_update_members.py) make that
claim reproducible. The hash-pinned Z9250 boot extractor yields the same
188,868-byte ramdisk, SHA-256
`2d272c692f986afa788a33ab77b6c6beb1649c32989ebc1d6d0db7bec5d6e356`.
The exact AVH19 guest results therefore apply to this update package too;
Z9250 hardware, installed version, recovery and an entry path remain
unverified.

The [independent AVH/AVIC firmware project](https://github.com/LennartF22/pioneer-firmware)
also lists AVH-W4500NEX in this generation. Its exact firmware bytes have
not been matched to the tested image, so it remains a lineage candidate.

The separate [AVIC-Z930DAB 1.06 update](avic20-offline.md) has
byte-identical DIO/AirPlay/IOS manager libraries and its own successful
stock-init ARM RTSP response run. Its boot ramdisk and `SMARTPHONEPlayer`
differ, so the AVIC result is recorded as an exact profile rather than
assumed from AVH19 lineage.

The earlier [AVH-Z9150BT 1.08 AVH18 update](avh18-offline.md) has a
distinct platform and boot ramdisk. Its `DIOPlayer`, `SMARTPHONEPlayer`
and `libairplay.so` match AVH19, while `libdioserver.so` and
`libiosmgr.so` differ. It has its own successful stock-init ARM service
run and remains a separate exact profile.
