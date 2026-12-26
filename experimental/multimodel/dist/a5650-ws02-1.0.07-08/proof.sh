#!/bin/sh
# First run stage for the verified DMH-A5450BT CarPlay entry.
set -eu
bb=/bin/busybox
if [ "${1:-}" = '--auth' ]; then
    dir=${2:-}
    case "$dir" in /media/sd*|/mnt/sd*) ;; *) exit 1 ;; esac
    IFS= read -r expected < "$dir/PIONEER_ROOT_HASH"
    case "$expected" in '$6$'*'$'*) ;; *) exit 1 ;; esac
    salt=${expected#\$6\$}
    salt=${salt%%\$*}
    [ -n "$salt" ] || exit 1
    printf 'Password: '
    IFS= read -r candidate || exit 1
    actual=$(printf '%s\n' "$candidate" | $bb cryptpw -m sha512 -S "$salt" -P 0)
    unset candidate
    if [ "$actual" != "$expected" ]; then
        echo 'Authentication failed'
        $bb sleep 2
        exit 1
    fi
    unset actual expected
    echo 'Authenticated temporary root console'
    exec /bin/ash -i
fi

dir=${1:-}
case "$dir" in /media/sd*|/mnt/sd*) ;; *) exit 20 ;; esac
[ -f "$dir/PIONEER_INSTALL_REQUEST" ] || exit 21
[ -f "$dir/PIONEER_ROOT_HASH" ] || exit 22
[ "$($bb id -u)" = 0 ] || exit 23
umask 077
{
    echo 'phase=started'
    echo "uid=$($bb id -u)"
    echo "kernel=$($bb uname -r)"
} > "$dir/PIONEER_INSTALL_RESULT.txt"
($bb ifconfig | $bb grep -F 'inet addr:192.168.0.1 ' ||
 $bb ip addr | $bb grep -F 'inet 192.168.0.1/') >/dev/null || {
    echo 'phase=hotspot_ip_missing' >> "$dir/PIONEER_INSTALL_RESULT.txt"
    exit 24
}
$bb tcpsvd 192.168.0.1 2323 /bin/sh "$dir/proof.sh" --auth "$dir" \
    >/tmp/pioneer-first-run-console.log 2>&1 &
listener=$!
$bb sleep 2
if ! $bb netstat -ltn | $bb grep -F '192.168.0.1:2323' >/dev/null; then
    echo 'phase=listener_failed' >> "$dir/PIONEER_INSTALL_RESULT.txt"
    $bb kill "$listener" 2>/dev/null || true
    exit 25
fi
echo 'phase=ready' >> "$dir/PIONEER_INSTALL_RESULT.txt"
