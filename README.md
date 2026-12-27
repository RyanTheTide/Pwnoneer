# Pwnoneer

Pwnoneer researches and builds owner-controlled access to Pioneer CarPlay
receivers. It groups models by **exact firmware bytes**, proves entry paths in
isolated ARM guests, and enables installation only after a matching receiver
has passed physical checks.

## Platform support

| Status | Models and firmware | What is proven |
| --- | --- | --- |
| **Released hardware support** | DMH-A5450BT `PIO_WS01_3.0.04` | Root access and password-protected console after cold boot on the owner's receiver. |
| **ARM proof, experimental** | DMH-A5650BT and SPH-DA77DAB `PIO_WS02_1.0.07/1.0.08`; archived DMH-W3000NEX `PIO_WS02_1.0.05`; DMH-AP6650BT and SPH-PF97BT `PIO_WS05_3.0.07` | Firmware-derived UID-0 command execution in isolated ARM guests. The clean W3000 guest used its own extracted userspace; two earlier supporting runs agreed. DA77DAB and PF97BT are byte-identical to their tested Gemini siblings at those exact versions. No physical installer claim. |
| **Update-derived ARM proof, experimental** | DMH-A5650BT `PIO_WS02_1.1.00`; SPH-DA77DAB, DMH-W3000NEX and DMH-W3050NEX `PIO_WS02_1.1.08`; DMH-AP6650BT and SPH-PF97BT `PIO_WS05_3.1.16` | Each exact ZIP has a hash-pinned offline profile: a private modified Gemini update passes modeled checks and its recarved rootfs executes a harmless UID-0 boot marker in ARM/QEMU. The two US ZIPs contain the same complete stock Gemini image as DA77DAB. Physical update acceptance and persistence are unproven. |
| **ARM network stack write, synthetic MFi guest** | AVH-Z9150BT/Z9100DAB/Z9100BT `1.08`; AVIC-Z910DAB/Z710DAB `1.06`; AVH-Z9200DAB/Z9250BT `1.07`; AVIC-Z920DAB/Z720DAB `1.07`; AVIC-Z930DAB and European AVIC-Z630BT/Z730DAB/Z830DAB/Z930DAB `1.06` | Each of five exact images showed a 17-byte network SETUP writing one byte beyond stock AirPlay's 16-byte stack output under guest-only MFi I2C responses. A bounded 160-byte request independently reached `__stack_chk_fail` in all five. No real-chip, code-execution, root or hardware result for these models. |
| **Firmware identified, ARM entry unproven** | DMH-Z6350BT, DMH-ZF9350BT, DMH-ZF7650BT, DMH-ZF8550BT, DMH-ZF8750BT, DMH-ZF9650BT, SPH-DA97DAB, SPH-EVO64DAB, SPH-EVO93DAB, SPH-EVO98DAB, SPH-EVO107DAB, SPH-EVO109DAB, DMH-WT7600NEX `3.05/3.09`, DMH-WT3800NEX `2.00`, DMH-WT6000NEX/WT5000NEX `3.02`, DMH-WT8000NEX `1.03` | Vendor and archived updates are identified. Full WT7600NEX `20MD` and WT3800NEX `23MD` programs match Australian family payloads after their model blocks. WT6000NEX/WT5000NEX join the `24MD` 3.02 program group; WT8000NEX is distinct from EVO109DAB. No decrypted ARM executable or entry proof for these MD packages. |
| **Catalogued lineups and lineage leads** | Japanese DMH-SF900/DMH-SF600 `3.02` | Pioneer lists model-specific updates. `DMH-SF900` appears in measured ZF7650BT update identifiers. Exact Japanese bytes and ARM behavior have not been checked. |

The [platform support matrix](docs/platform-support.md) lists exact versions,
firmware families, evidence, and remaining gates. [Porting notes](docs/porting.md)
explain how a model moves between these stages. Similar screens or a matching
model prefix do not establish compatibility.

## Use the released installer

The current public installer ZIP is for **DMH-A5450BT SoC
`PIO_WS01_3.0.04` only**. Follow the [A5450BT install, access, dump, and
recovery guide](docs/a5450-install.md). The installer checks the receiver's
exact build and binary hashes before changing persistent storage.

The [experimental WS02/WS05 candidates](experimental/multimodel/README.md)
remain separate from that release. They need physical USB, storage, recovery,
and service-health validation before becoming supported profiles.

For an unsupported wireless CarPlay receiver, run the standalone
[read-only hotspot probe](probe_carplay.py) from a computer joined to its
hotspot. For example, `python3 probe_carplay.py --interface wld0` checks a
short list of TCP ports and sends one normal RTSP `OPTIONS` to port 7000.
It writes a JSON report to the current directory. By default it does not
authenticate, send an exploit, install a file, or test root. Review device identifiers in
the report before sharing it.
If `OPTIONS` identifies an RTSP service, `--setup-control` can also try a
normal CarPlay authentication and **16-byte** `SETUP`. That optional mode
requires Python's `cryptography` package and may briefly interrupt an active
CarPlay session. `--boundary-probe` adds one 17-byte `SETUP` only after the
16-byte control succeeds, then checks whether the RTSP service still answers.
Run that explicit mode only while parked and with the receiver safe to reboot:
it may crash or restart CarPlay. Neither mode sends the A5450BT gadget payload
or proves code execution.

## Research and reproducibility

- [Research story](docs/technical-story.md): firmware extraction, media-format
  detours, ARM/QEMU results, hardware proof, and persistence.
- [Z/EVO firmware comparison](docs/z-series.md): `20MD`, `23MD` and `24MD`
  packages, cross-region OTA payload matches, and extraction limits.
- [A5650BT](docs/a5650-offline.md) and [AP6650BT](docs/ap6650-offline.md)
  offline ARM results.
- [W3000NEX 1.0.05](docs/w3000-1005-offline.md): independent exact-image
  ARM guest root marker from an archived WS02 update, with a
  [source-only replay harness](experimental/ws02_guest/README.md).
- [DA77DAB 1.1.08](docs/da77-1108-offline.md): exact latest-firmware
  CarPlay gate and update-derived ARM boot marker.
- [Current US WS02](docs/ws02-us-1108-offline.md): W3000NEX and W3050NEX
  exact-image comparison and separate update-derived ARM boot markers.
- [Gemini update path](docs/gemini-update-path.md): read-only stock checks
  verified across exact WS02 and WS05 packages, with entry still open.
- [WS01 sibling evidence](docs/ws01-siblings.md): FCC and firmware-derived
  leads for W2700NEX, W2770NEX and DA360DAB, with their missing gates.
- [AVH19/AVIC19/AVIC20 RTSP evidence](evidence/avh19-avic19-avic20-rtsp-options-guest.json):
  three exact extracted ARM images answered one benign guest-only OPTIONS
  request. No phone session or root proof.
- [AVH18/AVIC18 RTSP evidence](evidence/avh18-avic18-rtsp-options-guest.json):
  the two older exact ARM images answered the same bounded request.
- [Four-image synthetic MFi SETUP controls](evidence/avh18-avic18-avic19-avic20-setup-guest.json):
  eight paired runs accepted auth and 16/17-byte SETUP in their own exact
  ARM images.
- [Four-image network stack-write traces](evidence/avh18-avic18-avic19-avic20-network-stack-write-guest.json):
  GDB observed the byte past the 16-byte stack output change in each
  separate image under synthetic MFi responses.
- [AirPlay AES boundary lead](evidence/avh19-airplay-aes-boundary-guest.json):
  one exact stock library crosses a 16-byte output guard in a direct ARM
  guest call; network reachability and code execution remain unproved.
- [AVH19 MFi auth gate](evidence/avh19-auth-setup-mfi-gate-guest.json): a
  normal guest-only `/auth-setup` request reaches the missing I2C hardware
  dependency and receives `403`.
- [AVH19 synthetic MFi SETUP controls](evidence/avh19-synthetic-mfi-setup-guest.json):
  normal auth and 16/17-byte encrypted-key SETUP requests return `200` in
  the exact ARM guest.
- [AVH19 network stack-write trace](evidence/avh19-network-aes-stack-write-guest.json):
  GDB captured the stock decrypt call before and after the one-byte-long
  network request under synthetic MFi responses.
- [AVH19 stack-canary abort](evidence/avh19-network-canary-abort-guest.json):
  one bounded guest request changed the canary and reached its stock
  failure call; the original DIO process restarted.
- [Four-image canary follow-up](evidence/avh18-avic18-avic19-avic20-network-canary-guest.json):
  the same bounded synthetic-MFi request reached the stock failure call
  in each other exact image; immediate DIO process state varied.
- [AVH19 offline bring-up](docs/avh19-offline.md): official Z9200DAB
  ARM extraction and stock DIOPlayer RTSP response with synthetic guest inputs.
- [AVH18 offline bring-up](docs/avh18-offline.md): official Z9150BT 1.08
  ARM image and stock DIOPlayer RTSP response with synthetic guest inputs.
- [AVIC18 offline bring-up](docs/avic18-offline.md): shared Z910DAB/Z710DAB
  1.06 update and stock DIOPlayer RTSP response with synthetic guest inputs.
- [AVIC19 offline bring-up](docs/avic19-offline.md): shared Z920DAB/Z720DAB
  1.07 update and a stock DIOPlayer RTSP response with synthetic guest inputs.
- [AVIC20 offline bring-up](docs/avic20-offline.md): official Z930DAB
  ARM image and a stock DIOPlayer RTSP response with synthetic guest inputs.
- [Firmware fingerprint tool](experimental/fingerprint_update.py): inspect
  official update ZIPs and nested containers without publishing their vendor
  contents. Run `python3 experimental/fingerprint_update.py UPDATE.zip`.
- [ZIP member comparator](experimental/compare_update_members.py): verify
  exact shared firmware bytes across model and region update ZIPs.

Pwnoneer does not ship Pioneer firmware or claim support for a model from a
shared package alone.
