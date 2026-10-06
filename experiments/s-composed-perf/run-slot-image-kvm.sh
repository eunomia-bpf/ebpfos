#!/bin/sh
# Run the cached stock-verifier regression fixtures on the current S image.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
result=${1:?raw result directory required}
mkdir -p "$result"
result=$(realpath "$result")
work=$root/.build/tools/s-direct-slot
mode=${S_SLOT_RUN_MODE:-}
case "$mode" in
    '') expected='S_SLOT_PASS' ;;
    --rebind-raw|--rebind-context) expected='S_SLOT_RAPID_REBIND_PASS' ;;
    --roles) expected='S_SLOT_ROLES_PASS' ;;
    *) echo "unsupported fixture mode: $mode" >&2; exit 2 ;;
esac
cp "$work/root/init" "$work/slot-image-init-previous"
trap 'cp "$work/slot-image-init-previous" "$work/root/init"' EXIT
printf '%s\n' "$mode" > "$work/root/slot-run-mode"
cat > "$work/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox dmesg -n 1
/bin/busybox sleep 2
echo "S_SLOT_KERNEL $(/bin/busybox uname -a)"
echo "S_SLOT_CLOCK $(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
/bin/busybox env S_SLOT_TIMING=0 /slot-run $(/bin/busybox cat /slot-run-mode)
status=$?
echo "S_SLOT_CLOCK_END $(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
echo "S_SLOT_GUEST_EXIT status=$status"
/bin/busybox dmesg
/bin/busybox sleep 2
/bin/busybox reboot -f
INIT
chmod +x "$work/root/init"
sha256sum "$work/bzImage" "$work/root/"*.o "$work/root/slot-run" > "$result/identities.sha256"
cp "$work/root/init" "$result/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) | gzip -1 > "$work/initramfs.gz"
set +e
flock /workspaces/.agent-state/locks/kvm.lock \
timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2G \
    -kernel "$work/bzImage" -initrd "$work/initramfs.gz" \
    -append 'console=ttyS0 panic=-1 kunit.enable=0 clocksource=hpet' \
    -nographic -no-reboot > "$result/console.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" > "$result/qemu-exit.txt"
test "$status" -eq 0
rg -q '^S_SLOT_GUEST_EXIT status=0' "$result/console.log"
rg -q "^$expected" "$result/console.log"
if [ "$mode" = --roles ]; then
    python3 "$root/experiments/s-composed-perf/summarize-roles.py" "$result/console.log" > "$result/summary.json"
fi
rg '^S_SLOT_(CENSUS|PASS|GUEST_EXIT|PARALLEL_PASS|DRAIN_PASS|POINTER_CHANNEL)' "$result/console.log"
