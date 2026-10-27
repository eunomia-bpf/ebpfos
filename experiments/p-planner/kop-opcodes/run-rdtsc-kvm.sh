#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
out=${1:?results directory required}
image=${2:-$root/.build/kernel-x86_64/arch/x86/boot/bzImage}
mkdir -p "$out/rootfs/bin" "$out/rootfs/dev" "$out/rootfs/proc" "$out/rootfs/sys"
out=$(CDPATH='' cd -- "$out" && pwd)
cc -std=c11 -O2 -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
	-o "$out/rootfs/bin/probe-rdtsc" \
	"$root/experiments/p-planner/kop-opcodes/probe-rdtsc.c" \
	-l:libbpf.so.1 -lelf -lz
cp /bin/busybox "$out/rootfs/bin/busybox"
ldd "$out/rootfs/bin/probe-rdtsc" |
awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
	mkdir -p "$out/rootfs$(dirname "$lib")"
	cp -L "$lib" "$out/rootfs$lib"
done
cat > "$out/rootfs/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t devtmpfs devtmpfs /dev
echo RDTSC_GUEST_BEGIN
/bin/probe-rdtsc
echo RDTSC_PROBE_RC=$?
echo RDTSC_GUEST_END
/bin/busybox poweroff -f
INIT
chmod +x "$out/rootfs/init"
test -e "$out/rootfs/dev/console" || mknod "$out/rootfs/dev/console" c 5 1
test -e "$out/rootfs/dev/null" || mknod "$out/rootfs/dev/null" c 1 3
(cd "$out/rootfs" && find . -print | cpio -o -H newc 2> "$out/cpio.log" | gzip -1 > "$out/initramfs.cpio.gz")
git -C "$root/kernel" rev-parse HEAD > "$out/kernel-head.txt"
sha256sum "$image" > "$out/kernel-image.sha256"
set +e
python3 "$root/tools/kvm_guest/__init__.py" --timeout 240 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2048 \
	-kernel "$image" -initrd "$out/initramfs.cpio.gz" \
	-append 'console=ttyS0 init=/init panic=-1' -nographic -no-reboot \
	> "$out/guest.log" 2>&1
qemu_rc=$?
set -e
echo "$qemu_rc" > "$out/qemu-exit-code.txt"
grep -q 'smp: Brought up 1 node, 4 CPUs' "$out/guest.log"
grep -q 'RDTSC_JIT_NATIVE_HITS=1' "$out/guest.log"
grep -q 'RDTSC_CPU_PASS=3 rounds=16' "$out/guest.log"
grep -q 'RDTSCP_JIT_NATIVE_HITS=1' "$out/guest.log"
grep -q 'RDTSCP_CPU_PASS=3 rounds=16' "$out/guest.log"
grep -q 'CPUID_JIT_NATIVE_HITS=1' "$out/guest.log"
grep -q 'CPUID_CPU_PASS=3 leaves=4' "$out/guest.log"
grep -q 'PUSHF64_JIT_NATIVE_HITS=1' "$out/guest.log"
grep -q 'PUSHF64_CPU_PASS=3 rounds=16' "$out/guest.log"
grep -q 'IRQ_PAIR_JIT_NATIVE_HITS=1,1' "$out/guest.log"
grep -q 'IRQ_PAIR_CPU_PASS=3 rounds=16' "$out/guest.log"
grep -q 'IRQ_PAIR_UNMATCHED_PROG_LOAD=-1' "$out/guest.log"
grep -q 'IRQ_SYSCALL_JIT_NATIVE_HITS=1,1' "$out/guest.log"
grep -q 'IRQ_SYSCALL_CPU_PASS=3 rounds=16' "$out/guest.log"
grep -q 'IRQ_SYSCALL_UNMATCHED_PROG_LOAD=-1' "$out/guest.log"
for label in IRQ_STI_TC IRQ_STI_SYSCALL; do
	grep -q "${label}_JIT_NATIVE_HITS=1,1" "$out/guest.log"
	grep -q "${label}_CPU_PASS=3 rounds=16" "$out/guest.log"
	grep -q "${label}_UNMATCHED_PROG_LOAD=-1" "$out/guest.log"
	grep -q "${label}_RESTORE_ONLY_PROG_LOAD=-1" "$out/guest.log"
done
grep -q 'IRQ_GUARDED_JIT_NATIVE_HITS=1,1,1' "$out/guest.log"
grep -q 'IRQ_GUARDED_CPU_PASS=3 rounds=16' "$out/guest.log"
grep -q 'IRQ_GUARDED_UNMATCHED_PROG_LOAD=-1' "$out/guest.log"
grep -q 'BPF_EXIT instruction in main prog cannot be used inside bpf_local_irq_save-ed region' "$out/guest.log"
grep -q 'IRQ_GUARDED_FALSE_JIT_NATIVE_HITS=1,1,1' "$out/guest.log"
grep -q 'IRQ_GUARDED_FALSE_CPU_PASS=3 rounds=16' "$out/guest.log"
grep -q 'IRQ_TOKEN_WRITE_PROG_LOAD=-1' "$out/guest.log"
grep -q 'expected an initialized irq flag as arg#0' "$out/guest.log"
for number in 0 2 3 4; do
	grep -q "READ_CR${number}_JIT_NATIVE_HITS=1" "$out/guest.log"
	grep -q "READ_CR${number}_CPU_PASS=3 rounds=16" "$out/guest.log"
done
grep -q 'CLFLUSH_JIT_NATIVE_HITS=1' "$out/guest.log"
grep -q 'CLFLUSH_CPU_PASS=3 rounds=16' "$out/guest.log"
grep -q 'CLFLUSHOPT_JIT_NATIVE_HITS=1' "$out/guest.log"
grep -q 'CLFLUSHOPT_CPU_PASS=3 rounds=16' "$out/guest.log"
grep -q 'CLWB_JIT_NATIVE_HITS=1' "$out/guest.log"
grep -q 'CLWB_CPU_PASS=3 rounds=16' "$out/guest.log"
grep -q 'INVLPG_ADDR_JIT_NATIVE_HITS=1' "$out/guest.log"
grep -q 'INVLPG_ADDR_CPU_PASS=3 addresses=3 rounds=16' "$out/guest.log"
grep -q 'PREFETCHT0_JIT_NATIVE_HITS=1' "$out/guest.log"
grep -q 'PREFETCHT0_CPU_PASS=3 rounds=16' "$out/guest.log"
grep -q 'PREFETCHW_JIT_NATIVE_HITS=1' "$out/guest.log"
grep -q 'PREFETCHW_CPU_PASS=3 rounds=16' "$out/guest.log"
grep -q 'RDTSC_PROBE_RC=0' "$out/guest.log"
grep -q 'RDTSC_GUEST_END' "$out/guest.log"
