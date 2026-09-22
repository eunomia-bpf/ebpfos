#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
# The kernel finishes probing the PS/2 controller asynchronously, and its
# console output shares this UART.  One of its lines can land inside the
# workload token, which reads as a missing token on a valid run.  Quiesce the
# kernel console before the runner prints its oracle.
/bin/busybox dmesg -n 1 2>/dev/null || true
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
