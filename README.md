# Pioneer DMH-A5450BT boot root

Owner-tested root access for the **DMH-A5450BT, SoC `PIO_WS01_3.0.04`**. The
release stages a first-run USB script through the CarPlay service, then
installs a password-protected root console that starts on later boots.

The [research story](docs/technical-story.md) covers the firmware work,
BMP/GIF detours, QEMU tests, physical proof, and persistence.
The [A5650BT offline research note](docs/a5650-offline.md) records a
separate WS02 guest result; the installer below does not support that model.
The [AP6650BT offline note](docs/ap6650-offline.md) records a separate
WS05 3.0.07 result and the newer 3.1.x key-length gate; it is not an
installer profile either.
The [porting matrix](docs/porting.md) tracks other models and the evidence
needed to add them without weakening the exact-build gates.
The [wireless CarPlay target matrix](docs/wireless-targets.md) tracks shared
firmware images and the current ARM proof level across families.
[Experimental WS02/WS05 installer candidates](experimental/multimodel/README.md)
are available for review in the RC; they have QEMU proof only.

## Install

Use a Linux computer with Python 3.10+, `cryptography`, `ip`, `iw`,
`findmnt`, `lsblk`, and `openssl`. You need a FAT32 USB stick and a parked
vehicle or bench receiver.

1. Extract the [release ZIP](dist/Pioneer-DMH-A5450BT-3.0.04-boot-root-installer.zip) on the computer. Leave the USB plugged into the computer for staging.
2. Find the USB mount path and the Wi-Fi interface you will use for the receiver hotspot. Run:

   ```bash
   python3 install.py --self-check
   python3 install.py --usb /run/media/USER/USB_LABEL --interface WIFI_INTERFACE --parked
   ```

3. Choose a root password. When the script asks, move the USB to the Pioneer, join its `DMH-A5450BT_*` Wi-Fi hotspot, and press Enter.
4. After installation, fully power off the receiver for about 20 seconds, power it back on with the USB still inserted, reconnect the computer to the same hotspot, and press Enter. The script verifies root and removes the temporary USB password hash.

After a successful install, join the hotspot and connect with a Telnet client
to `192.168.0.1:23` using the password you chose. The service is compatible
with Telnet clients; it uses BusyBox `tcpsvd` rather than stock `telnetd`.
The password travels in cleartext on that Wi-Fi network.

The installer checks the exact kernel, SoC build, CarPlay/GOC executable
hashes, and stock NVM driver hash **before writing NVM**. It keeps the stock
driver both on the USB and in NVM. It does not include Pioneer firmware or
flash the bootloader, kernel, SDK, or application partitions. See
[recovery and test limits](docs/install-notes.md) before using it.

## Reuse one prepared USB on another same-build unit

Prepare the stick **once** while it is on Neo:

```bash
python3 install.py --prepare-reusable --usb /run/media/USER/USB_LABEL
```

Choose a password for that stick. Insert it in a fresh DMH-A5450BT with
the **same verified SoC build**, join that unit's hotspot, then run on Neo:

```bash
python3 install.py --skip-usb --interface WIFI_INTERFACE --parked
```

Enter the stick's password. This run does not require the USB to return to
Neo. It retains the first-run files for the next unit and archives the
previous stock-driver backup before saving the new unit's backup. The
same root password is installed on every unit you use with this stick;
prepare a separate stick when you want separate passwords. This new reuse
mode is awaiting a physical second-unit test.

**Status:** the fresh-stock installer completed on the owner's installed
Australian unit: temporary root, stock-driver backup, NVM install, cold
boot, and password-protected UID-0 login. The spare also passed a cold
boot with its USB removed. See the [hardware result](docs/evidence.md).

## Dump the firmware after root

Insert a FAT32 USB stick with at least 600 MiB free into the receiver and
join its hotspot from the Linux computer. Run:

```bash
python3 install.py --dump --interface WIFI_INTERFACE --parked
```

Enter the root-console password when prompted. The script reads all 25 MTD
partitions twice, once as logical data and once with NAND out-of-band bytes,
and writes hashes and logs to `DMH_A5450BT_DUMP` on the USB. It does not
flash anything. After it reports completion, move the USB back to Linux:

```bash
python3 install.py --verify-dump --usb /run/media/USER/USB_LABEL
```

The 50-file dump is about 535 MB and contains private NVM/userdata. Keep it
off a public repo. [Dump details](docs/install-notes.md#nand-dump-demo).
