#!/bin/sh
set -eu
root=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel)
image=${1:?usage: run-kvm-sync.sh BZIMAGE CONFIG}
config=${2:?kernel .config required}
run="$root/results/e2-sync-kvm-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$run/root/bin" "$run/root/dev" "$run/root/proc" "$run/root/sys" "$run/root/mnt"
cc -O2 -static -Wall -Wextra -Werror -DE2_SCALE "$root/experiments/e2-ownership/workload.c" -o "$run/root/bin/e2-workload"
cc -O2 -static -pthread -Wall -Wextra -Werror "$root/experiments/e2-ownership/sync-stress.c" -o "$run/root/bin/e2-stress"
cc -O2 -static -Wall -Wextra -Werror "$root/experiments/e2-ownership/guest-exit.c" -o "$run/root/bin/e2-exit"
cp /usr/bin/busybox "$run/root/bin/busybox"
cat >"$run/root/init" <<'EOF'
#!/bin/busybox sh
export PATH=/bin
/bin/busybox mount -t proc proc /proc || /bin/e2-exit 2
/bin/busybox mount -t sysfs sysfs /sys || /bin/e2-exit 3
/bin/busybox mount -t tracefs tracefs /sys/kernel/tracing || /bin/e2-exit 4
/bin/busybox mount -t tmpfs tmpfs /mnt || /bin/e2-exit 5
cd /sys/kernel/tracing || /bin/e2-exit 6
echo 0 >tracing_on
echo global >trace_clock || /bin/e2-exit 7
echo 16384 >buffer_size_kb
echo >trace
for event in lock_acquire lock_acquired lock_release; do
    echo 1 >"events/lock/$event/enable" || /bin/e2-exit 8
done
echo 1 >tracing_on
/bin/e2-workload
base=$?
echo 'E2OP BEGIN busybox_dd_cat' >trace_marker
/bin/busybox dd if=/dev/zero bs=4096 count=1 2>/dev/null | /bin/busybox cat >/dev/null
echo 'E2OP END busybox_dd_cat' >trace_marker
/bin/e2-stress
stress=$?
echo 0 >tracing_on
echo E2_TRACE_BEGIN
/bin/busybox cat trace
echo E2_TRACE_END
if [ "$base" -ne 0 ] || [ "$stress" -ne 0 ]; then /bin/e2-exit 9; fi
/bin/e2-exit 0
EOF
chmod +x "$run/root/init"
mknod "$run/root/dev/console" c 5 1
mknod "$run/root/dev/null" c 1 3
(cd "$run/root" && find . -print | cpio -o -H newc) 2>"$run/cpio.log" | gzip -1 >"$run/initramfs.gz"
{
  git -C "$root" rev-parse HEAD
  git -C "$root" ls-tree HEAD kernel
  sha256sum "$image" "$config" "$run/initramfs.gz"
  printf 'cpus=4\nram_mib=2048\n'
} >"$run/provenance.txt"
set +e
timeout 240 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2048 \
  -device isa-debug-exit,iobase=0xf4,iosize=0x01 \
  -kernel "$image" -initrd "$run/initramfs.gz" \
  -append 'console=ttyS0 panic=-1 nokaslr no_hash_pointers kunit.enable=0' \
  -nographic -no-reboot >"$run/console.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" >"$run/qemu.exit"
printf '%s\n' "$run"
test "$status" -eq 1
grep -q '^E2_GUEST_EXIT status=0' "$run/console.log"
grep -q '^E2_TRACE_END' "$run/console.log"
for group in pipe splice epoll unix; do
  grep -q "^E2_STRESS_RESULT $group ops=96 status=0" "$run/console.log"
done
