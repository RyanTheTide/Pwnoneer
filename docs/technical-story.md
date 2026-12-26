# A USB stick, an orange square, and a root shell

*Research and hardware testing by Ryan, with extensive AI-assisted reverse engineering and test automation. December 2026.*

This started with a fairly ordinary annoyance. My 2018 Amarok's cluster
could say **Audio Active**, and the Pioneer could show the track on its own
screen, but the track and navigation details were not making it back to the
factory display. The steering wheel buttons worked. The return path did not.

To find out whether that metadata was accessible, we needed to understand
the DMH-A5450BT itself. That turned into firmware extraction, a lot of ARM
QEMU, an orange BMP square, a GIF hiding in an MP3, a real CarPlay root
shell, and finally a spare unit that starts a password-protected root
console after a cold boot with **no USB attached**.

This article is the route we took, including the roads that went nowhere.
The [release ZIP](../dist/Pioneer-DMH-A5450BT-3.0.04-boot-root-installer.zip)
is separate from the research notes, and the [evidence index](evidence.md)
records the key hashes and proof boundaries.

## First, what is this thing?

The Australian unit reported SoC `PIO_WS01_3.0.04` and MCU
`PIO_WM01_3.0.00`. The spare reported the same versions. It is a 32-bit
ARMv7 Sunplus **GEMINI** platform running Linux `4.9.217`, Qt `5.3.2`,
glibc `2.18`, DirectFB, and an eCos side for parts of the media and device
stack. This is embedded Linux, not Android. The live spare later identified
a Cortex-A7 CPU, Realtek RTL8821CS SDIO Wi-Fi, Goodix touch input, an
800×480 framebuffer, and a `galcore` graphics device. We have not read a
silicon marking for the exact SoC package or GPU core.

The flash layout mattered more than the marketing label. There are 25 SPI
NAND partitions. Root, SDK, and application images mount read-only as
SquashFS; `nvm` and `userdata` mount read-write as YAFFS2. So the first
question was not “how do we flash a new OS?” It was “where can we get one
trusted process to run code, and what does it already load from writable
storage?”

## Firmware archaeology across three regions

The Australian update was not available as a useful public download, so we
started with Pioneer's [Indian DMH-A5450BT firmware](https://pioneer-india.in/download-center/335/dmh-a5450bt-firmware-update/),
whose SoC version was `3.0.04`. Pioneer also published a later
[Brazilian DMH-A5450BT update](https://pioneer.com.br/downloads/) for the
XFBR market. Both are for the same model family; neither was installed onto
the Australian unit.

The Indian `CUST_PIO.BIN` was not a plain filesystem image. We decoded the
update script, followed its partition offsets and AES-decrypt commands,
recovered the update's decryption parameters, and extracted the kernel,
rootfs, SDK, and application images **offline**. The extracted filesystem
trees were then compared by path and SHA-256. No modified update was put
into a receiver, and the repo does not ship Pioneer firmware or the
decryption key.

The Indian and Brazilian extracted trees were remarkably close: **59/60**
same-path regular rootfs files, **470/472** SDK files, and **88/91**
application files matched byte-for-byte. In particular, the CarPlay server
and plugin matched. We still did not call the whole builds identical;
their kernels and some configuration and radio files differ. After gaining
access to the installed Australian unit, we hashed its live
`apple_carplay_server` and `libcarplay_plugin.so`: both matched those exact
Indian/Brazilian reference binaries. That was the point where the offline
proxy became target-specific evidence.

We also used [Dual DMCPA10W community research](https://github.com/honeybugserial/Dual-DMCPA10W---Things-of-Interest/blob/main/README.MD)
to identify the shared Techwin/Sunplus SDK lineage. In the common paths we
compared, **435/472 SDK files** and **55/60 rootfs files** matched Pioneer.
The branded application did not: only **5/47 application files** matched.
Dual's factory-test tricks were useful leads, not commands we could simply
paste into a Pioneer. The same applied to [other Sunplus USB autorun work](https://github.com/jvfigueiro/sphe8368-headunit-modding)
and [Pioneer WS02 firmware modding](https://github.com/TechIdiots-LLC/W3050NEX-firmware):
excellent maps of the territory, but different products and different
boot paths.

## The orange square, the GIF, and the CVE rabbit hole

Qt `5.3.2` predates the fixes in Qt's [2015 image-format security advisory](https://lists.qt-project.org/pipermail/announce/2015-April/000067.html):
**CVE-2015-1858** for BMP, **CVE-2015-1859** for ICO, and
**CVE-2015-1860** for GIF. We did not discover or assign these CVEs.
We identified old code in this firmware, checked the relevant decode paths,
and asked which of them the Pioneer actually used.

| Format | What we observed | Where that stopped |
| --- | --- | --- |
| BMP/RLE8 | An isolated Indian Qt guest reached an interactive root shell from a malformed BMP. A fuller `appman` guest decoded and corrupted memory in a different heap layout, so that shell payload did **not** transfer. On the Australian unit, a malformed wallpaper-list file froze the spinner until an ignition cycle. A valid RLE8 file showed the expected orange square in both Picture and Wallpaper. | The hardware freeze is a real failure, not proof of hardware code execution. We never claimed the isolated BMP shell ran in the full UI or on the car. |
| GIF | The picture browser did not list GIF, but a playable MP3 with embedded GIF album art **did** show its cover on the installed unit. The extracted eCos-to-Qt route carried the artwork offset into `QImageReader`. A matched malformed GIF caused allocator corruption in a fuller Indian `appman` guest. | Benign hardware decode and guest corruption are separate facts. No malformed GIF shell or hardware crash was proved. |
| ICO | A malformed artwork case changed adjacent heap bytes in a reference guest. On hardware, the MP3 played but the ICO cover was not displayed. | No proven ordinary hardware ICO decode path and no useful code execution. |

That table hides a lot of very unglamorous work. We used matched benign and
malformed files, identical filename lengths where heap layout mattered,
GDB watchpoints, allocator traces, and fresh guest runs. One promising BMP
result turned out to depend on an artificially small heap. Another was
confounded by different filename lengths. We kept those corrections in the
record because the difference between “the parser is broken” and “this
app's normal workflow gives me code execution” is the entire challenge.

The media work was still worth doing. It proved real input routes and gave
us a repeatable testing discipline. It just was not the route that got us
onto the receiver.

## A QEMU test bench instead of a pile of guesses

We could not boot the stock Sunplus kernel as though QEMU's generic `virt`
machine were the original board. We instead ran the **unmodified extracted
ARM applications and libraries** under an ARM Linux guest, with narrow
models for the hardware they needed. The CarPlay server initially stopped
at a product check mapping `/dev/mem` near `0x9c000000`; a guest-only model
of that mapping let stock startup proceed. MFi certificate/signature
callbacks were modeled for the offline session. Those models were never
presented as physical-device behavior.

The speedup came from making each gate reproducible. A listener-ready QEMU
snapshot was saved only after stock startup succeeded, TCP port 7000 was
listening, and a benign `OPTIONS` control returned 200. We loaded fresh
copies of that snapshot for each candidate, ran a normal 16-byte encrypted
SETUP as control, then changed one input at a time. No waiting through a
whole boot and no stale crash state between cases. For the image decoders,
the small method harnesses gave fast feedback; fuller `appman` guests told
us when that feedback did not survive the real allocation context.

Then the CarPlay path started giving us the sort of answers we had wanted
from BMP. The plugin identified itself as an older CarPlay Communication
Plug-in R15E10 lineage. Apple's [CVE-2025-24132 advisory](https://support.apple.com/en-euro/122403)
describes a local-network crash fixed in R18.1; a [public crash PoC](https://github.com/TheGamingGallifreyan/LiberationPlay-CVE-2025-24132-AirBourne-POC)
pointed at an oversized encrypted `ekey` in RTSP `SETUP`. Our exact-binary
analysis found that the decoded key length reached the AES copy into a
fixed stack area without the expected 16-byte bound. The public advisory
does not claim our eventual root chain; that is what our local tests add
for this specific old build.

The QEMU ladder went from a bounded control to a concrete result:

1. A normal 16-byte key completed `/auth-setup` and `SETUP` with RTSP 200.
2. Two 192-byte keys with different plaintext patterns faulted at matching
   chosen addresses; GDB captured the selected program counter.
3. A stock-only continuation executed input-supplied ARM instructions in
   the modeled guest, then a separate run executed `/bin/sh -c id` as root.
4. A 384-byte run established an interactive guest shell and answered
   `id` from the former CarPlay process.
5. A more robust continuation used fixed addresses in the non-PIE
   `apple_carplay_server`, avoiding reliance on a plugin load address.
   It called stock `system@plt` with a short command that looks for
   `proof.sh` on `/media/sd*`.

Finally, a virtual FAT32 stick completed the full **CarPlay → USB script →
password prompt → UID 0** chain in QEMU. The control rejected a wrong
password and accepted the test password. This was a rehearsal with real
reference binaries and explicit guest hardware models, not a claim that
QEMU had emulated the whole head unit.

```mermaid
flowchart LR
  A[CarPlay RTSP SETUP] --> B[Stock root CarPlay process]
  B --> C[USB proof.sh]
  C --> D[Temporary authenticated root console]
  D --> E[Verified stock-driver backup]
  E --> F[NVM loader wrapper]
  F --> G[Password-gated console on cold boot]
```

## The part that actually happened in the car

With the Amarok parked, we first did the boring checks on the Australian
receiver: correct hotspot, a direct route to `192.168.0.1`, `AirTunes/365.10.3`
on port 7000, successful ordinary MFi authentication, and a normal 16-byte
SETUP. Port 2323 was closed beforehand. We then sent **one** guarded
oversized request.

The request itself timed out. That alone would have proved nothing. The
new password prompt on port 2323, the USB result file saying `uid=0`, and
an authenticated `/bin/busybox id` returning `uid=0(root) gid=0(root)`
were the proof. The USB did not autorun; the CarPlay process ran the staged
script. We tried a `ROOT OK` DirectFB marker too. Its process exited 0,
but Ryan did not see it, so the display was **not** counted as proof.

With root, we read the running system and made verified NAND backups before
changing persistence. Each of the installed and spare units yielded
25 logical partition images plus 25 with NAND out-of-band data:
**50 files, 553,648,128 bytes per unit**. The original firmware partitions
were not reflashed. Private NAND images are deliberately absent from this
repo because writable partitions can contain owner data and credentials.
The release now includes that read-only acquisition as a post-root demo:
`install.py --dump` asks for the Telnet password, starts the same logical
and with-OOB `nanddump` passes on a receiver-attached FAT32 stick, and
`install.py --verify-dump` checks every resulting size and SHA-256 after
the stick returns to Linux. It does not erase or write any MTD partition.

## The boot path hiding in writable NVM

The stock `gocsdk` service calls `drvier_init` during boot and loads
`/media/flash/nvm/goc/libGbtsDriver.so`. That path is on writable YAFFS2,
even though the main application and SDK are read-only. We made a same-size
ARM wrapper that loads the untouched vendor driver from
`libGbtsDriver.stock.so`, forwards its tested exports, and starts our
launcher. The original bytes are also backed up on USB.

We did not start by trusting a permanent modification. On the sacrificial
spare, a **one-boot** wrapper wrote a marker, removed its own path, and the
next cold boot restored the stock driver with its original hash. Then the
persistent wrapper wrote one line on each of two separate power-cut boots
while the home screen and Bluetooth/GOC services still came up. A later
wrapper started a password-gated console on the receiver hotspot at port
23. After a software reboot it returned; after a **full power cut with the
USB removed**, it returned again and `id` still said root. The boot log had
five entries, the stock companion hash was unchanged, and no USB volume
was mounted.

This is a Telnet-client-compatible `tcpsvd` service, not the stock
`telnetd`. It listens on the receiver's hotspot IP, uses a salted SHA-512
password verifier in NVM, and sends the password in cleartext over that
private Wi-Fi link. The release installer prompts for a new password,
backs up the stock driver before replacement, asks for a cold boot, and
checks the result. The fresh-stock flow subsequently completed on the
installed Australian unit. The first attempt exposed a host parser bug
after temporary root and before any NVM write; the corrected run installed
the wrapper, verified a cold-boot root login, and removed the temporary
USB password hash. Ryan also reports a separate boot with the USB removed
before running the NAND demo. That extra power cycle is owner observation,
while the installer log itself records its cold boot with USB inserted.

The bundled NAND demo then read all 25 partitions in both logical and
OOB-inclusive form. A dropped host console session made the polling
command report failure near the end, but the receiver wrote
`DUMP_COMPLETE`; Neo independently verified all **50 images and
553,648,128 bytes** against the USB manifests. The release fixes host
polling to reconnect after that kind of drop. We have not needed to run
the reconnect branch on hardware yet.

## What this unlocks, and what it does not

We can now inspect iAP2 and CarPlay metadata from the receiver instead of
guessing at it from pictures. That was the original Amarok-cluster goal.
Root does not magically make the Pioneer send route or track text to the
VW cluster; the metadata observer and vehicle-side output remain separate
work. Nor did we prove every old decoder bug exploitable on hardware.

The useful result here is narrower and stronger: **on this verified
DMH-A5450BT build, we got root from CarPlay, found a writable boot-loaded
library, preserved the stock driver, and proved a password-gated root
console survived a cold boot without USB.**

The community work saved us time, especially the shared Techwin firmware
lineage, earlier Sunplus research, and the public CarPlay crash lead. The
AI agents did a lot of the offline trace, guest construction, and test
iteration; Ryan set the scope, supplied the units, ran the physical tests,
and called out results that did not match the easy story. That combination
is why the dead ends are here too. They tell the next person which parts
were actually measured.

## Beyond the A5450BT

Pwnoneer now tracks Pioneer models by exact update bytes in the
[platform matrix](platform-support.md). The newer Z/EVO `20MD`/`23MD`/`24MD`
updates have not yielded ARM executables; shared encrypted payloads are
research groups, not installer profiles. The older AVH18/19 and AVIC18/19/20
PRG updates are extractable. Five exact platform images have reached stock
Android-init service startup in isolated ARM/QEMU guests.

For the newer Maestro-capable ZF7650BT family, a [Pioneer India 1.03
update](../evidence/zf7650-9650-103-prg.json) names ZF7650BT and
ZF9650BT and delivers a single 230 MB `.PRG` instead of the later
Australian nested `24MD` ZIP. The direct PRG also has high-entropy bytes
throughout and no raw executable marker. The packaging difference gives
another exact source to study, but still no ARM runtime for that family.

The [AVH19 guest work](avh19-offline.md) went farther. A plain guest had
`IOSMgr` and DIO Binder names but no CarPlay listener. We traced the
missing audio-policy service, an audio-track fault, the DIO client
registration, the notification's CarPlay-ready bit, wireless setup type,
and a wait for Bluetooth address. With each missing guest condition supplied
explicitly inside QEMU, the extracted stock `DIOPlayer` owned IPv4 and
IPv6 TCP listeners on port 7000 in repeated runs. That is an ARM
runtime milestone for the exact AVH-Z9200DAB 1.07 image and its
byte-identical Z9250BT 1.07 sibling. The same synthetic conditions were
then run against the independently extracted [AVIC19](avic19-offline.md)
and [AVIC20](avic20-offline.md) platforms. Both exact images produced a
stock `DIOPlayer`-owned port 7000 listener; ten relevant stock components
match AVH19 byte for byte. One further [guest-only loopback OPTIONS
request per exact image](../evidence/avh19-avic19-avic20-rtsp-options-guest.json)
returned `RTSP/1.0 200 OK` from stock DIOPlayer. The AVIC guests also
recorded DIO tombstones. These remain offline, synthetic-condition
protocol results, with no phone handshake, new-model root entry or
receiver installation.

The older [AVH18 and AVIC18 images](../evidence/avh18-avic18-rtsp-options-guest.json)
have distinct `libiosmgr.so` and `libdioserver.so` bytes. Their relevant
status and notification offsets were checked in those exact libraries,
then each image ran with its own stock ramdisk and platform. Both stock
`DIOPlayer` processes returned `RTSP/1.0 200 OK` to one loopback OPTIONS
request under the same explicit guest-only conditions. All five extracted
AVH/AVIC images now have this bounded protocol result; none has a real
phone handshake or a model-specific root entry proof.

Public [AirBorne CarPlay research](https://www.oligo.security/blog/pwn-my-ride-exploring-the-carplay-attack-surface)
led us to a different candidate in the identical stock AirPlay library.
The exact SETUP code forwards an encrypted-key length to an AES decrypt
routine with a 16-byte stack output. A [direct AVH19 ARM guest
probe](../evidence/avh19-airplay-aes-boundary-guest.json) kept an adjacent
guard intact at length 16 and changed it at 17 and 32. This establishes
a concrete output-boundary primitive under synthetic MFi state. At that
stage network delivery and root remained unproved; the handler's stack
canary still needed an exact guest check.

The [first normal auth request](../evidence/avh19-auth-setup-mfi-gate-guest.json)
from a binary-safe client reached the AVH19 stock listener and returned
`403`. A guest-only open trace showed the exact MFi code trying the
absent `/dev/i2c-1` device after the request. That establishes the current
QEMU hardware gate. A [synthetic I2C model](../evidence/avh19-synthetic-mfi-setup-guest.json)
then answered the stock signing commands. Normal auth and both 16-byte
and 17-byte encrypted-key SETUP controls returned `200` in separate
exact-image guest runs. An [exact before/after GDB trace](../evidence/avh19-network-aes-stack-write-guest.json)
then measured the stock decrypt output pointer at `sp+0x50`. The byte at
`sp+0x60` stayed unchanged for the 16-byte control and changed across
the 17-byte network call. That closes the isolated network-to-stack-write
gate for this AVH19 image under synthetic MFi responses. Real MFi
authentication, code execution, root and physical support remain open.

The [canary-boundary run](../evidence/avh19-network-canary-abort-guest.json)
sent one 160-byte encrypted-key SETUP in the isolated guest. GDB saw the
four-byte canary change, then stopped at the stock handler's
`__stack_chk_fail` call. The client received no SETUP response and the
guest DIO process restarted. This supports a network-triggered crash
under synthetic MFi responses, not a code-execution or hardware result.

We then ran the paired 16/17-byte auth and SETUP controls against the
four other exact extractable platform images: [AVH18, AVIC18, AVIC19 and
AVIC20](../evidence/avh18-avic18-avic19-avic20-setup-guest.json). All
eight runs returned `200` for both methods under guest-only MFi I2C
responses. [Four separate GDB traces](../evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json)
then recorded the length-17 stock decrypt call and an adjacent-byte
change in each image. Thus all five extracted AVH/AVIC platforms now
have an individually measured network-to-stack-write result under
synthetic MFi responses. A [separate 160-byte canary-boundary run in
each of the other four images](../evidence/avh18-avic18-avic19-avic20-network-canary-guest.json)
also changed the stock canary and reached `__stack_chk_fail`. AVIC18
and AVIC20 had a replacement DIO PID at the immediate check; AVH18
and AVIC19 had none then. Real MFi authentication, code execution,
root and physical results remain open.

## Cross-region MD update families

The [CarAVAssist 2.0.2 app and live OTA indexes](../evidence/ota-20md-23md-families.json)
gave us a better model map for the newer encrypted packages. The app's
model asset links nine `KM`/`KB045` platform codes to receiver names;
its inspected download path retrieves split files and sends them to the
receiver. The current `20AVH` index contains 20 delivery variants at
3.09, and `23MID-DA` contains seven at 2.00. A read-only checker found
that every variant's first 8 MiB matches the relevant Australian
program payload after the model blocks; later chunk CRC lists also
agree within each family.

We then reconstructed two complete OTA programs from the published
chunks. North American WT7600NEX 3.09 matches Australian Z6350BT 3.09
at every byte from `0x200` to EOF. North American WT3800NEX 2.00
likewise matches Australian ZF8550BT 2.00. The other 25 deliveries
remain prefix and manifest matches; their full program bytes have not
been compared. Neither complete program yields plaintext ARM code.
The separate [PxLink app lead](../evidence/pxlink-firmware-lead.json)
identifies a firmware-distribution path for the newer EVO/ZF models,
with no API response or executable extraction yet.

Pioneer's current WT6000NEX and WT5000NEX 3.02 ZIPs extend the
`24MD` program group across the US and Australian/European regions.
Their complete program payloads after the 512-byte header match the
ZF7650BT/EVO98DAB/EVO107DAB 3.02 bytes, while `SYSTEM.DAT` differs.
The WT8000NEX 1.03 ZIP is `KB122/XNUC` but its program differs from
EVO109DAB `KB122/XNEU` in size and payload hash. The [read-only nested
package checks](../evidence/us-maestro-24md-packages.json) identify
these analysis groups without extracting a CarPlay executable.

## Archived W3000NEX ARM guest

An [archived W3000NEX 1.0.05 ZIP](w3000-1005-offline.md) supplied a
separate extractable WS02 image. Its stock CarPlay server and plugin
match the previously tested A5650BT 1.0.07 files exactly, but the
proof did not stop at the component hashes. We booted the W3000 rootfs,
SDK and app in the isolated ARM guest, checked normal auth and SETUP,
then observed a `uid=0(root)` marker from the bounded command test in
a guest built from W3000 stock userland alone. Two earlier runs with
reference helpers agreed. [Hash-pinned runs](../evidence/w3000-1005-arm-guest.json). This
adds offline proof for that archived W3000 build. Pioneer lists
model-specific current 1.1.08 packages; this old wireless entry does
not transfer to their newer CarPlay code. No W3000 hardware or
persistence result is implied.
The [published guest harness](../experimental/ws02_guest/README.md)
rebuilds the W3000 userspace image and guest-only models from source;
its normal auth, SETUP and UID-0 stages reproduced the result.

Pioneer subsequently published model-specific W3000NEX and W3050NEX
1.1.08 ZIPs. [Direct hashes](../evidence/ws02-us-1108-exact.json) show
their five member files match each other, and their complete Gemini
image matches the earlier DA77DAB 1.1.08 update. This makes the
newer CarPlay key-length gate an exact-code result for both US packages.
Each US ZIP then passed its own modeled modified-update check and
generic ARM stock/modified rootfs boot pair, with a UID-0 marker only
in the modified guest. Hardware acceptance, persistence and recovery
remain model-specific gates.
