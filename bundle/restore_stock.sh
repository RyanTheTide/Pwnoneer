#!/bin/sh
# Manual restoration of the original NVM driver from its verified companion.
set -eu
bb=/bin/busybox
[ "${1:-}" = '--execute-restore' ] || { echo 'EXPLICIT_FLAG_REQUIRED'; exit 2; }
[ "$( $bb id -u )" = 0 ] || { echo 'ROOT_REQUIRED'; exit 2; }
target=/media/flash/nvm/goc/libGbtsDriver.so
companion=/media/flash/nvm/goc/libGbtsDriver.stock.so
expected=c316fa6f27a55df0d821d334e054de8dd2b59b7f4825d10c1e9d1e57f628f074
hash() { set -- $($bb sha256sum "$1"); echo "$1"; }
$bb mount | $bb grep -q '/media/flash/nvm type yaffs2 (rw,' || { echo 'NVM_RW_MOUNT_NOT_VERIFIED'; exit 3; }
[ -f "$companion" ] && [ "$(hash "$companion")" = "$expected" ] || { echo 'COMPANION_NOT_VERIFIED'; exit 3; }
tmp=$target.restore.$$
$bb cp "$companion" "$tmp"
$bb chmod 600 "$tmp"
[ "$(hash "$tmp")" = "$expected" ] || { echo 'RESTORE_COPY_MISMATCH'; exit 4; }
$bb mv "$tmp" "$target"
$bb sync
[ "$(hash "$target")" = "$expected" ] || { echo 'RESTORE_FINAL_MISMATCH'; exit 5; }
echo 'STOCK_NVM_DRIVER_RESTORED'
