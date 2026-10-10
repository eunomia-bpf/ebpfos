#!/bin/sh
set -eu
root=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel)
image=${1:?usage: run-kvm.sh PATH-TO-bzImage PINNED-SOURCE-COMMIT}
source_commit=${2:?pinned source commit required for provenance}
config=${3:-$root/results/e2-ir-20261001/pinned-build/.config}
scale=0
if [ "$#" -ge 3 ]; then scale=1; fi
run="$root/results/e2-kvm-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$run/root/bin" "$run/root/dev" "$run/root/proc" "$run/root/sys" "$run/root/mnt"
if [ "$scale" -eq 1 ]; then
  cc -O2 -static -Wall -Wextra -Werror -DE2_SCALE "$root/experiments/e2-ownership/workload.c" -o "$run/root/bin/e2-workload"
else
  cc -O2 -static -Wall -Wextra -Werror "$root/experiments/e2-ownership/workload.c" -o "$run/root/bin/e2-workload"
fi
cc -O2 -static -Wall -Wextra -Werror "$root/experiments/e2-ownership/guest-exit.c" -o "$run/root/bin/e2-exit"
cp /usr/bin/busybox "$run/root/bin/busybox"
cat >"$run/root/init" <<'EOF'
#!/bin/busybox sh
export PATH=/bin
/bin/busybox mount -t proc proc /proc || /bin/e2-exit 2
/bin/busybox mount -t sysfs sysfs /sys || /bin/e2-exit 3
/bin/busybox mount -t tracefs tracefs /sys/kernel/tracing || /bin/e2-exit 4
/bin/busybox mount -t tmpfs tmpfs /mnt || /bin/e2-exit 5
echo 0 >/sys/kernel/tracing/tracing_on
echo 8192 >/sys/kernel/tracing/buffer_size_kb
echo >/sys/kernel/tracing/trace
echo 1 >/sys/kernel/tracing/tracing_on
/bin/e2-workload
status=$?
echo 'E2OP BEGIN busybox_dd_cat' >/sys/kernel/tracing/trace_marker
/bin/busybox dd if=/dev/zero bs=4096 count=1 2>/dev/null | /bin/busybox cat >/dev/null
echo 'E2OP END busybox_dd_cat' >/sys/kernel/tracing/trace_marker
echo 0 >/sys/kernel/tracing/tracing_on
echo E2_TRACE_BEGIN
/bin/busybox cat /sys/kernel/tracing/trace
echo E2_TRACE_END
/bin/e2-exit "$status"
EOF
chmod +x "$run/root/init"
mknod "$run/root/dev/console" c 5 1
mknod "$run/root/dev/null" c 1 3
(cd "$run/root" && find . -print | cpio -o -H newc) 2>"$run/cpio.log" | gzip -1 >"$run/initramfs.gz"
{
  git -C "$root" rev-parse HEAD
  printf 'kernel_source_commit=%s\n' "$source_commit"
  sha256sum "$config"
  sha256sum "$image" "$run/initramfs.gz"
  printf 'cpus=4\nram_mib=2048\n'
} >"$run/provenance.txt"
set +e
timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2048 \
  -device isa-debug-exit,iobase=0xf4,iosize=0x01 \
  -kernel "$image" -initrd "$run/initramfs.gz" \
  -append 'console=ttyS0 panic=-1 nokaslr kunit.enable=0' -nographic -no-reboot \
  >"$run/console.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" >"$run/qemu.exit"
printf '%s\n' "$run"
test "$status" -eq 1
grep -q '^E2_TRACE_END' "$run/console.log"
grep -q '^E2_GUEST_EXIT status=0' "$run/console.log"
operations='pipe_write pipe_read tmpfs_write tmpfs_read splice_file_pipe splice_pipe_file'
if [ "$scale" -eq 1 ]; then
  operations="$operations eventfd_write eventfd_read timerfd_settime timerfd_read epoll_ctl epoll_wait unix_write unix_read"
fi
for operation in $operations; do
  expected=4096
  case "$operation" in
    eventfd_write|eventfd_read|timerfd_read|unix_write|unix_read) expected=8 ;;
    timerfd_settime|epoll_ctl) expected=0 ;;
    epoll_wait) expected=1 ;;
  esac
  grep -q "^E2_RESULT $operation got=$expected expected=$expected" "$run/console.log"
done
python3 "$root/tools/ownership/parse_trace.py" "$run/console.log" "$run/dynamic-counts.tsv"
