#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox dmesg -n 1 2>/dev/null || true
/bin/runner
status=$?
sync
/bin/guest-debug-exit "$status"
echo EBPFOS_ISA_DEBUG_EXIT_RETURNED
/bin/busybox poweroff -f
