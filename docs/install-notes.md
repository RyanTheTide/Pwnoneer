# Pioneer DMH-A5450BT boot-root installer

The distribution ZIP contains exactly three top-level files:

1. `install.py`: Linux host staging, guarded CarPlay entry, password setup, NVM install orchestration, and cold-boot verification.
2. `proof.sh`: the first-run USB root stage. It starts a temporary password-gated console on port 2323.
3. `persistence.tar.gz`: the self-authored boot wrapper, its C source, NVM console scripts, a fresh-stock install script, and a stock restore helper.

No Pioneer firmware or original vendor driver is included. The installer
copies the original driver from the owner's unit to both USB and writable
NVM before replacing its active NVM pathname.

## Supported target and host

This package is deliberately gated to the verified DMH-A5450BT SoC build
`PIO_WS01_3.0.04`, Linux `4.9.217` ARMv7, the known CarPlay and GOC binary
hashes, and the original NVM driver SHA-256
`c316fa6f27a55df0d821d334e054de8dd2b59b7f4825d10c1e9d1e57f628f074`.
It stops on a mismatched or previously modified unit.
The host can check the hotspot and RTSP identity before the first entry,
but it cannot hash the receiver's executable until temporary root access
exists. The exact on-device hashes are checked **before any NVM write**.

Use a Linux computer with Python 3.10+, the Python `cryptography` module,
`ip`, `iw`, `findmnt`, `lsblk`, and `openssl`. The target USB must be a mounted
FAT32 stick. The head unit must be on a bench or parked. The computer must
join the head unit's own Wi-Fi hotspot before the CarPlay step.

## Run

Extract the ZIP on the Linux computer. With the FAT32 USB mounted on that
computer, optionally copy `proof.sh` to the root of the USB. The installer
also copies it if absent. Run:

```bash
python3 install.py --self-check
python3 install.py --usb /run/media/USER/USB_LABEL --interface WIFI_INTERFACE --parked
```

The installer prompts for a password of at least 12 printable ASCII
characters. It writes only a salted SHA-512 verifier to the USB; the
cleartext stays in the running host process. It stages the package, then
asks you to eject the USB and insert it into the Pioneer. Connect the host
to the Pioneer hotspot and press Enter. It sends one guarded CarPlay entry,
authenticates to the temporary root console, verifies the stock firmware
and driver hashes, makes two stock driver backups, and installs the NVM
wrapper plus password verifier.

When prompted, fully cut power to the receiver for about 20 seconds and
power it back on **with the USB still inserted**. Reconnect the host to the
same hotspot and press Enter. The installer verifies a UID-0 login on port
23, the active wrapper and stock companion hashes, a new boot marker, and
the normal GOC/Bluetooth processes. It then removes the temporary USB
password verifier, first-run script, and request marker. The stock driver
backup remains on USB. Keep your chosen password for later logins.

Afterward, join the receiver hotspot and connect with any ordinary Telnet
client to `192.168.0.1` port `23`. The listener is a Telnet-client-compatible
BusyBox TCP service, not the stock `telnetd`. The password travels in
cleartext inside the receiver hotspot, so keep that network private.

## Verification and recovery

The wrapper binary and its launcher were verified in two separate ARM
guest boots. The same wrapper was installed on the owner's spare and
verified after a software reboot and a full power cut with no USB attached.
The CarPlay entry and predecessor USB stage were also proved against the
owner's spare. The corrected fresh-stock installer then completed on the
owner's installed Australian unit: temporary root, verified stock-driver
backups, NVM wrapper install, cold-boot UID-0 login, and removal of the
temporary USB password hash. The first attempt stopped before NVM writes
because the host parsed the USB root path too strictly; the successful
run used the corrected parser.

The ZIP contains `restore_stock.sh` inside `persistence.tar.gz`, and the
installer leaves the unmodified driver at
`/media/flash/nvm/goc/libGbtsDriver.stock.so` and on USB as
`PIONEER_STOCK_DRIVER_BACKUP.so`. If the installer stops before its final
verification, it does not delete those backups or the USB stage.

The installer sends the malformed CarPlay SETUP only once. If a run stops,
inspect its mode-0600 JSON result under
`~/.local/state/pioneer-boot-root-installer/` and the USB's
`PIONEER_INSTALL_RESULT.txt`. Do not rerun against a partially installed
unit. If the USB stock backup does **not** exist, the NVM replacement was
not reached; after checking that the receiver is still stock, remove only
the installer's USB stage files (`proof.sh`, `PIONEER_ROOT_HASH`,
`PIONEER_INSTALL_REQUEST`, `PIONEER_INSTALL_RESULT.txt`, and
`.PIONEER_BOOT_ROOT`) before starting a fresh run. If the USB stock backup
exists, preserve it and the NVM companion and check the unit's current
driver hash or seek recovery through the temporary console or UART.

## Reusable USB mode

`--prepare-reusable --usb MOUNT_PATH` stages `proof.sh`, the USB access
password verifier, and the persistence bundle once, without sending a
CarPlay request. On each fresh unit with the exact supported build,
`--skip-usb --interface WIFI_INTERFACE --parked` prompts for that password,
uses the pre-staged stick already in the receiver, and runs the same
fresh-stock hash and NVM gates. It retains the USB first-run files after
a successful cold boot. If a stock-driver backup remains at the USB root
from a previous install, the host checks its pinned hash and moves it to
`PIONEER_PRIOR_BACKUPS/backup-N.so` before the next install writes its own
root-level backup. The NVM stock companion is unique to each receiver.

The stick's password becomes the persistent root password on every unit
installed through it. Treat the stick and password as credentials; use
separate sticks for separate passwords. The reuse mode is new and has
passed package/stage checks but has not yet been tested on a second
physical unit. It never relaxes the exact kernel, SoC, CarPlay, GOC, or
stock-driver hash gates.

## NAND dump demo

After boot-root is working, place one FAT32 USB stick with at least
600 MiB free in the receiver. Join its hotspot and run
`python3 install.py --dump --interface WIFI_INTERFACE --parked`. Enter the
root-console password at the prompt. The host sends the included
`dump_on_receiver.sh` over that authenticated session, verifies its hash,
then runs it detached on the receiver. The script is derived from the
read-only `nanddump` procedure run on both owner units. It saves 25 logical
images and 25 OOB-inclusive images, a partition list, file hashes, sizes,
and per-partition logs to `DMH_A5450BT_DUMP` on the USB. It never invokes
`nandwrite`, `flash_erase`, or the Pioneer updater.

When the host reports `DUMP_COMPLETE`, move the USB to Linux and run
`python3 install.py --verify-dump --usb /run/media/USER/USB_LABEL`. The
verifier checks every image against its recorded hash and expected MTD
size. A complete dump is 553,648,128 bytes across 50 images on the two
owner units. NVM and userdata can contain personal information and
credentials; keep the dump private. The packaged `--dump` command ran on
the installed unit after persistence was installed. The host console
connection dropped during its final polling step, but the receiver wrote
`DUMP_COMPLETE`, both manifests contained 25 entries, and
`--verify-dump` independently checked all 50 images and 553,648,128 bytes.
The host polling code now reconnects and resumes checking if its console
connection drops; that reconnection branch has not yet needed a live run.
