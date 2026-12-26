#!/bin/sh
# Fresh-stock-only installer for the verified DMH-A5450BT SoC 3.0.04.
set -eu
bb=/bin/busybox
usb=${1:-}
[ "${2:-}" = '--execute' ] || { echo EXPLICIT_FLAG_REQUIRED; exit 2; }
case "$usb" in /media/sd*|/mnt/sd*) ;; *) echo BAD_USB_PATH; exit 2 ;; esac
[ "$($bb id -u)" = 0 ] || { echo ROOT_REQUIRED; exit 2; }
bundle=$usb/.PIONEER_BOOT_ROOT
nvm=/media/flash/nvm/goc
target=$nvm/libGbtsDriver.so
companion=$nvm/libGbtsDriver.stock.so
backup=$usb/PIONEER_STOCK_DRIVER_BACKUP.so
console=$nvm/root_console
stock_hash=c316fa6f27a55df0d821d334e054de8dd2b59b7f4825d10c1e9d1e57f628f074
wrapper_hash=39944f0460c9bbbdd11c364f7d9b0d4cc5086fdfc1f338f1b654744d5cfb10a0
carplay_hash=fd5d0ff325ae44184c9228cabe600f8dcbc0218fd9eb09098359341e01b52e09
gocsdk_hash=0c47a2b9853df8d981846b664f968cd8db9fe6ea8425da81d042805c766eb474
hash() { set -- $($bb sha256sum "$1"); echo "$1"; }
size() { set -- $($bb wc -c < "$1"); echo "$1"; }

[ "$($bb uname -r)" = 4.9.217 ] && [ "$($bb uname -m)" = armv7l ] || { echo KERNEL_MISMATCH; exit 3; }
$bb grep -Fq 'SP_CONFIG_MODEL_CUSTOMER_VERSION PIO_WS01_3.0.04' /usr/local/sdkinfo.rc || { echo SOC_VERSION_MISMATCH; exit 3; }
[ "$(hash /usr/local/bin/apple_carplay_server)" = "$carplay_hash" ] || { echo CARPLAY_BINARY_MISMATCH; exit 3; }
[ "$(hash /usr/local/bin/gocsdk)" = "$gocsdk_hash" ] || { echo GOCSDK_BINARY_MISMATCH; exit 3; }
$bb mount | $bb grep -q '/media/flash/nvm type yaffs2 (rw,' || { echo NVM_NOT_RW; exit 3; }
usbdev=${usb##*/}
$bb mount | $bb grep -Fq "$usbdev type vfat (rw," || { echo USB_NOT_RW; exit 3; }
[ -f "$target" ] && [ -f "$bundle/wrapper.so" ] && [ -f "$usb/PIONEER_ROOT_HASH" ] || { echo FILE_MISSING; exit 3; }
[ ! -e "$companion" ] && [ ! -e "$backup" ] && [ ! -e "$console" ] || { echo ALREADY_STAGED; exit 3; }
[ "$(hash "$target")" = "$stock_hash" ] && [ "$(size "$target")" = 1117032 ] || { echo STOCK_DRIVER_MISMATCH; exit 3; }
[ "$(hash "$bundle/wrapper.so")" = "$wrapper_hash" ] && [ "$(size "$bundle/wrapper.so")" = 1117032 ] || { echo WRAPPER_MISMATCH; exit 3; }
for file in auth_tcp.sh telnet_compat.sh start_root_console.sh; do
    [ -f "$bundle/$file" ] || { echo SCRIPT_MISSING; exit 3; }
done
[ "$(hash "$bundle/auth_tcp.sh")" = 58d667cbc7dbb812afb13be11199adc0989b573ed39cb382ca6aa19003481c85 ] || { echo AUTH_SCRIPT_MISMATCH; exit 3; }
[ "$(hash "$bundle/telnet_compat.sh")" = f9061ab4c0377ece36f567a682ec38468806d3368dad6a7ff41a9bd0db27d090 ] || { echo TELNET_SCRIPT_MISMATCH; exit 3; }
[ "$(hash "$bundle/start_root_console.sh")" = 358fc94431265c2e5c0cae07110628f5a59355eec2a5765993d94cd409cf179a ] || { echo START_SCRIPT_MISMATCH; exit 3; }
IFS= read -r stored_hash < "$usb/PIONEER_ROOT_HASH"
case "$stored_hash" in '$6$'*'$'*) ;; *) echo PASSWORD_HASH_INVALID; exit 3 ;; esac
unset stored_hash

# Both stock backups are verified before the active target is touched.
$bb cp "$target" "$backup"
$bb sync
[ "$(hash "$backup")" = "$stock_hash" ] || { echo USB_BACKUP_MISMATCH; exit 4; }
$bb cp "$target" "$companion"
$bb chmod 600 "$companion"
$bb sync
[ "$(hash "$companion")" = "$stock_hash" ] || { echo NVM_BACKUP_MISMATCH; exit 4; }
$bb mkdir "$console"
$bb chmod 700 "$console"
for file in auth_tcp.sh telnet_compat.sh start_root_console.sh; do
    $bb cp "$bundle/$file" "$console/$file"
    $bb chmod 700 "$console/$file"
    [ "$(hash "$console/$file")" = "$(hash "$bundle/$file")" ] || { echo SCRIPT_COPY_MISMATCH; exit 4; }
done
$bb cp "$usb/PIONEER_ROOT_HASH" "$console/password.sha512"
$bb chmod 600 "$console/password.sha512"
[ "$(hash "$console/password.sha512")" = "$(hash "$usb/PIONEER_ROOT_HASH")" ] || { echo PASSWORD_HASH_MISMATCH; exit 4; }

temp=$target.install.$$
trap '$bb rm -f "$temp"' EXIT HUP INT TERM
$bb cp "$bundle/wrapper.so" "$temp"
$bb chmod 600 "$temp"
[ "$(hash "$temp")" = "$wrapper_hash" ] || { echo WRAPPER_COPY_MISMATCH; exit 5; }
$bb mv "$temp" "$target"
$bb sync
[ "$(hash "$target")" = "$wrapper_hash" ] || { echo FINAL_WRAPPER_MISMATCH; exit 5; }
echo PERSISTENCE_INSTALLED
