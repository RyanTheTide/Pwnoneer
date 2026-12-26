#!/bin/sh
# Read all 25 SPI NAND MTD partitions to the owner's FAT32 USB. No flash writes.
set -u
bb=/bin/busybox
usb=${1:-}
case "$usb" in /media/sd*|/mnt/sd*) ;; *) echo BAD_USB_PATH; exit 10 ;; esac
[ "$($bb id -u)" = 0 ] || { echo ROOT_REQUIRED; exit 11; }
[ "$($bb uname -r)" = 4.9.217 ] || { echo KERNEL_MISMATCH; exit 12; }
$bb grep -Fq 'SP_CONFIG_MODEL_CUSTOMER_VERSION PIO_WS01_3.0.04' /usr/local/sdkinfo.rc || { echo BUILD_MISMATCH; exit 13; }
[ -c /dev/mtd0 ] && [ -f /proc/mtd ] || { echo MTD_MISSING; exit 14; }
[ "$($bb grep -c '^mtd[0-9]*:' /proc/mtd)" = 25 ] || { echo PARTITION_COUNT_MISMATCH; exit 15; }
usbdev=${usb##*/}
$bb mount | $bb grep -Fq "$usbdev type vfat (rw," || { echo FAT32_USB_NOT_RW; exit 16; }
available=$($bb df -k "$usb" | $bb awk 'NR==2 {print $4}')
[ -n "$available" ] && [ "$available" -ge 614400 ] || { echo USB_NEEDS_600_MIB_FREE; exit 17; }
root=$usb/DMH_A5450BT_DUMP
[ ! -e "$root" ] || { echo DUMP_DIRECTORY_ALREADY_EXISTS; exit 18; }
$bb mkdir "$root" || exit 19
$bb mkdir "$root/logical" "$root/with_oob" "$root/per_partition_logs" || exit 19
exec >"$root/run.log" 2>&1
echo DUMP_START
$bb id
$bb uname -a
$bb cat /proc/mtd >"$root/proc_mtd.txt"
$bb cat /proc/partitions >"$root/proc_partitions.txt"
$bb cat /proc/cmdline >"$root/proc_cmdline.txt"
$bb mount >"$root/mounts.txt"
$bb ps >"$root/processes.txt"
$bb netstat -ltn >"$root/listeners.txt"
$bb df -h "$usb" >"$root/usb_free_before.txt"
for path in /usr/local/bin/apple_carplay_server /usr/local/lib/libcarplay_plugin.so \
            /usr/local/bin/apple_iap_server /usr/local/lib/libspiap2.so* \
            /usr/local/lib/libiap_client.so* /usr/local/lib/libGbtsTask.so \
            /media/flash/nvm/goc/libGbtsDriver.so /media/flash/nvm/goc/libGbtsDriver.stock.so; do
    [ -f "$path" ] && $bb sha256sum "$path" >>"$root/installed_file_hashes.txt"
done

failures=0
for pass in logical with_oob; do
    echo "PASS_BEGIN $pass"
    n=0
    while [ "$n" -le 24 ]; do
        output=$root/$pass/mtd$n.bin
        log=$root/per_partition_logs/$pass-mtd$n.log
        echo "BEGIN $pass mtd$n"
        if [ "$pass" = with_oob ]; then
            $bb nanddump -o --bb padbad -f "$output" "/dev/mtd$n" >"$log" 2>&1
            rc=$?
        else
            $bb nanddump --bb padbad -f "$output" "/dev/mtd$n" >"$log" 2>&1
            rc=$?
        fi
        echo "END $pass mtd$n rc=$rc"
        if [ "$rc" -eq 0 ]; then
            $bb wc -c "$output" >>"$root/$pass-sizes.txt"
            $bb sha256sum "$output" >>"$root/$pass-sha256.txt"
        else
            failures=$((failures+1))
            $bb tail -n 8 "$log"
        fi
        n=$((n+1))
    done
    echo "PASS_END $pass failures=$failures"
    $bb sync
done

$bb df -h "$usb" >"$root/usb_free_after.txt"
if [ "$failures" -eq 0 ]; then
    echo DUMP_COMPLETE >"$root/DONE"
    echo DUMP_COMPLETE
else
    echo "DUMP_PARTIAL failures=$failures" >"$root/PARTIAL"
    echo "DUMP_PARTIAL failures=$failures"
fi
$bb sync
