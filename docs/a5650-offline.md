# DMH-A5650BT WS02: offline research status

This is an **experimental reference result**, separate from the released
DMH-A5450BT installer. The owner's A5650BT screen reports
`PIO_WS02_1.0.07`. Pioneer Australia's official [1.0.07](https://www.pioneer.com.au/wp-content/uploads/2025/01/DMH-A5650BT-1.0.07.zip)
and [1.0.08](https://www.pioneer.com.au/wp-content/uploads/2024/02/DMH-A5650BT-1.0.08.zip)
packages have byte-identical CarPlay server, CarPlay plugin, `gocsdk`, and
`libGbtsTask.so` files. They use ARM hard-float glibc 2.30; the A5450BT
uses a different soft-float ABI and different binaries.

Pioneer Australia's [SPH-DA77DAB 1.0.07](https://www.pioneer.com.au/wp-content/uploads/2025/01/SPH-DA77DAB-1.0.07.zip)
and [1.0.08](https://www.pioneer.com.au/wp-content/uploads/2024/02/SPH-DA77DAB-1.0.08.zip)
packages have **byte-identical complete `CUST_PIO.BIN` images** to the
respective A5650BT versions. The [cross-model hash record](../evidence/cross-model-firmware.json)
pins both pairs. This transfers the firmware-derived ARM results to those
exact DA77 images, not physical DA77 install or service behavior.

## CarPlay gate

The exact public 1.0.07 and 1.0.08 userspaces each passed a benign
`/auth-setup` and 16-byte SETUP in isolated ARM/QEMU guests. With explicit
guest-only models for the Sunplus product-check MMIO and MFi replies, the
1.0.07 plugin produced two input-selected crash addresses for equal-length
192-byte keys. A separate 384-byte key selected gadgets in its own stock
non-PIE server and ran `/bin/busybox id` as UID 0 into a guest marker.
The full 1.0.08 guest independently produced the same UID-0 marker. This
proves **offline root command execution**, not an interactive or physical
A5650BT shell. [Curated results](../evidence/a5650-offline.json).

The [official 1.1.00 package](https://www.pioneer.com.au/shop/car/multimedia-receivers/wireless-receivers/dmh-a5650bt/)
has the **same server** but a different CarPlay plugin. Its QEMU guest
accepted a 16-byte key and rejected 17-, 192-, and 384-byte keys with
RTSP 466 while the listener stayed live. The 1.0.07/1.0.08 oversized-key
method is therefore **not** a 1.1.00 method. This observed gate does not
prove the newer firmware has no other vulnerabilities.

A separate 1.1.00 guest used encryption type 32 with a 192-byte key. It
also returned RTSP 466 and left OPTIONS responsive, so that tested type
does not bypass the key-length gate. Pioneer Australia's product page still
lists 1.1.00, while a [separate regional download list](https://pioneercarentertainment.com/software-and-firmware/)
now lists `V1.105`. No bytes from that later regional package have been
compared; the 1.1.00 ARM result must not be projected onto it.

The exact gate is now located in the extracted ARM plugin. In 1.0.08,
`AirPlayReceiverServerControl` loads the supplied key length into `r2`
at `0xe790` and calls the decrypt routine at `0xe794` without a preceding
16-byte equality check on that length. In 1.1.00, it loads the key length
at `0xe9ca`, compares it with 16 at `0xe9cc`, branches away on mismatch,
then uses the validated 16-byte value for the decrypt call at `0xe9e0`.
This matches the guest's 16-byte success and 17-byte RTSP 466 response.
The newer plugin is byte-identical to AP6650BT 3.1.16, so this instruction
gate is shared by those exact builds. [Curated gate evidence](../evidence/gemini-key-gate.json).

Pioneer Europe's [DA77DAB 1.1.08](da77-1108-offline.md) release has
byte-identical CarPlay server and plugin binaries to A5650BT 1.1.00.
Its own ARM guest confirmed a normal 16-byte SETUP and rejection of a
17-byte key, then a separate private update-derived UID-0 boot marker.
That latest DA77 result is specific to its official ZIP; it is not an
A5650BT 1.1.08 update claim.

The official 1.1.00 Gemini update also passes every [modeled stock-package
integrity check](gemini-update-path.md) from independent WS02 prior art.
A private rebuilt update with a harmless `rcS` marker passed the modeled
checks; its recarved rootfs executed the marker as UID 0 under generic
ARM/QEMU, while a stock rootfs control did not. This is a separate
**offline update-derived execution proof**, with no modified A5650BT
hardware flash, secure-boot or persistence result.

An additional isolated comparison held `ekey` at 16 bytes and varied the
`eiv` plist field. The 1.1.00 guest returned SETUP 200 for 17-, 192-, and
384-byte `eiv` values and remained responsive to OPTIONS; the 1.0.08 guest
also returned 200 with 384 bytes. This is unchanged input acceptance, with
no observed crash or code execution. It does not bypass the newer `ekey`
length gate or demonstrate a vulnerability.

The [published AirBorne analysis](https://www.oligo.security/blog/airborne)
describes a `/getProperty` plist type-confusion route in other AirPlay
implementations. Matched fresh 1.1.00 guests returned 404 to both a
dictionary and an array on `POST /getProperty`; the listener stayed live.
The plugin's actual `POST /command` route returned 454 for a dictionary
without an active session and 400 for a top-level array, again with a live
listener. These controls do not show that the published type-confusion
route is reachable in this Pioneer build or that `/command` accepts a
non-dictionary root object. Those initial controls had no active session.

Follow-up guests did establish a normal `/auth-setup` and SETUP session,
then sent the accepted `requestUI` command. A dictionary `params` control,
an array `params` variant, and an integer `url` variant all returned 200;
OPTIONS remained 200. This only shows that those bounded type changes did
not fault this guest. It does not establish their semantics or rule out
other type-sensitive command paths.

## GOC persistence gate

In official 1.0.08, the embedded stock GOC driver is a
**1,120,764-byte hard-float ELF**, SHA-256
`34678da8710493c9d6f9b57e3aac2f72cc768339a1557bae51e67adcabd6bd47`.
`libGbtsTask.so` and `gocsdk` are byte-identical between 1.0.07 and
1.0.08. A same-size, hard-float wrapper built from
[`bundle/wrapper.c`](../bundle/wrapper.c) had SHA-256
`b66d5b0c42ed854b845e7e95e732e5a3a5ad7f7bf3f9a9e3955fc937a77157e0`.
It loaded the untouched vendor companion and forwarded `driver_version`
(`D4.7N`) in a direct guest check.

More importantly, a clean guest disk and the **stock 1.0.08 `gocsdk`
service** reached that wrapper on two separate QEMU boots. Its NVM marker
grew **one line, then two**, while wrapper and stock-companion hashes
remained unchanged. The guest used ext4 as a writable NVM analogue and
had no real Bluetooth UART; the service logged UART failures. This is an
offline boot-loader and persistence result. It does **not** verify YAFFS2,
normal Bluetooth operation, or a cold boot on the owner's physical unit.

## What is in this RC

The RC records these tests and their exact hashes. Its installer ZIP is
still **A5450BT-only**. The A5650BT needs an independent physical first
stage, readback of its installed GOC driver, backed-up NAND, and a
reversible hardware boot test before an installer can honestly claim
support. The A5450BT wrapper binary, stock-driver hash, and installer
version gates must not be reused on WS02.
