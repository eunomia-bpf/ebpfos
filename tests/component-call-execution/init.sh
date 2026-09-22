#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
mode=$(/bin/busybox cat /opt/component-call/mode 2>/dev/null)
/bin/runner "$mode"
status=$?
if [ "$mode" = exit-fail ] && [ "$status" -eq 0 ]; then
	status=7
fi
sync
/bin/guest-debug-exit "$status"
echo EBPFOS_ISA_DEBUG_EXIT_RETURNED
/bin/busybox poweroff -f
