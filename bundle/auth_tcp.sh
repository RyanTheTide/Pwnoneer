#!/bin/sh
# Password gate for the owner's receiver-hotspot console.
set -eu
bb=/bin/busybox
dir=/media/flash/nvm/goc/root_console
IFS= read -r expected < "$dir/password.sha512"
case "$expected" in '$6$'*'$'*) ;; *) exit 1 ;; esac
salt=${expected#\$6\$}
salt=${salt%%\$*}
[ -n "$salt" ] || exit 1
printf 'Password: '
IFS= read -r candidate || exit 1
actual=$(printf '%s\n' "$candidate" | $bb cryptpw -m sha512 -S "$salt" -P 0)
unset candidate
if [ "$actual" != "$expected" ]; then
    printf 'Authentication failed\r\n'
    $bb sleep 2
    exit 1
fi
unset actual expected
printf 'Authenticated root console\r\n'
exec /bin/ash -i
