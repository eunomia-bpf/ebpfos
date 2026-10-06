#!/bin/busybox sh
export PATH=/bin
export E1_LOG_LEVEL=1 E1_LIBBPF_DEBUG=0
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
busybox mount -t devtmpfs devtmpfs /dev
echo F_GUEST_BEGIN
busybox uname -a
busybox dmesg | busybox grep 'smp: Brought up'
if [ -e /component-load ]; then export E1_COMPONENT=1; fi
busybox sh -c 'echo EBPFOS | busybox cat; busybox cat /hello' > /tmp/load-control-before.out
native_status=$?
if busybox grep -q ' ebpfos_component_typed_enter$' /proc/kallsyms; then
    echo UNIFIED_TYPED_LEASE present
else
    echo UNIFIED_TYPED_LEASE absent
fi
if [ -e /composition-manifest ]; then
    /f-load /composition-manifest
    echo "COMPOSED_GUEST_EXIT $?"
else
while read -r key; do
    echo "F_CASE_BEGIN ${key}__unit__closure"
    busybox timeout -s KILL 30 /f-load "/objects/${key}__unit__closure.o" > /tmp/case.log 2>&1
    status=$?
    echo F_LOG_GZIP_BEGIN
    busybox gzip -c /tmp/case.log | busybox base64
    echo F_LOG_GZIP_END
    echo "F_CASE_RC ${key}__unit__closure $status"
    echo "F_CASE_END ${key}__unit__closure"
done < /cases
fi
# This load-only runner installs no native bindings. This control is useful
# output evidence but establishes no execution of the admitted exports.
busybox sh -c 'echo EBPFOS | busybox cat; busybox cat /hello' > /tmp/load-control-after.out
after_status=$?
busybox cmp /tmp/load-control-before.out /tmp/load-control-after.out
equal_status=$?
echo "UNIFIED_NATIVE_CONTROL before=$native_status after=$after_status equality=$equal_status bound=0"
echo F_GUEST_END
# A forced reboot can interrupt the UART before the final compressed case
# reaches the host. Drain serial output before reboot, as in the entry tests.
busybox sleep 2
busybox reboot -f
