#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/runner $(/bin/busybox cat /opt/component-call/mode 2>/dev/null)
status=$?
sync
/bin/busybox reboot -f
exit "$status"
