#!/bin/sh
# Started by the NVM Bluetooth-driver wrapper on each boot.
bb=/bin/busybox
dir=/media/flash/nvm/goc/root_console
n=0
while [ "$n" -lt 60 ]; do
    if $bb ip addr | $bb grep -F 'inet 192.168.0.1/' >/dev/null 2>&1; then
        exec $bb tcpsvd 192.168.0.1 23 /bin/sh "$dir/telnet_compat.sh" \
            >/tmp/pioneer-boot-root-console.log 2>&1
    fi
    n=$((n+1))
    $bb sleep 1
done
exit 1
