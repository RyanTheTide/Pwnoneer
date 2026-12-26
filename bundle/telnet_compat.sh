#!/bin/sh
# Normalize Telnet client's CRLF for BusyBox ash over tcpsvd's TCP socket.
exec 3>&1
/bin/busybox tr -d '\r' | /bin/sh /media/flash/nvm/goc/root_console/auth_tcp.sh >&3
