#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
out=${1:?results directory required}
program=${2:?source-lifted BPF .text required}
image=${3:-$root/.build/kernel-x86_64/arch/x86/boot/bzImage}
mkdir -p "$out/rootfs/bin" "$out/rootfs/dev" "$out/rootfs/proc" "$out/rootfs/sys"
out=$(CDPATH='' cd -- "$out" && pwd)
cc -std=c11 -O2 -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
	-o "$out/rootfs/bin/probe-pushf-binding" \
	"$root/experiments/p-planner/kop-opcodes/probe-pushf-binding.c" \
	-l:libbpf.so.1 -lelf -lz
cc -O2 -static -o "$out/rootfs/bin/f-exit" "$root/experiments/e1-carrier/exit.c"
cp "$program" "$out/rootfs/bin/guest-valid.text"
cp /bin/busybox "$out/rootfs/bin/busybox"
ldd "$out/rootfs/bin/probe-pushf-binding" |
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
echo PUSHF_BINDING_GUEST_BEGIN
/bin/probe-pushf-binding
echo PUSHF_BINDING_PROBE_RC=$?
echo PUSHF_BINDING_GUEST_END
/bin/f-exit || /bin/busybox poweroff -f
INIT
chmod +x "$out/rootfs/init"
test -e "$out/rootfs/dev/console" || mknod "$out/rootfs/dev/console" c 5 1
test -e "$out/rootfs/dev/null" || mknod "$out/rootfs/dev/null" c 1 3
(cd "$out/rootfs" && find . -print | cpio -o -H newc 2> "$out/cpio.log" | gzip -1 > "$out/initramfs.cpio.gz")
sha256sum "$image" > "$out/kernel-image.sha256"
set +e
python3 "$root/tools/kvm_guest/__init__.py" --timeout 240 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2048 \
	-device isa-debug-exit,iobase=0xf4,iosize=0x04 \
	-kernel "$image" -initrd "$out/initramfs.cpio.gz" \
	-append 'console=ttyS0 init=/init panic=-1' -nographic -no-reboot \
	> "$out/guest.log" 2>&1
qemu_rc=$?
set -e
echo "$qemu_rc" > "$out/qemu-exit-code.txt"
case "$qemu_rc" in 0|1) ;; *) exit 1 ;; esac
grep -q 'smp: Brought up 1 node, 4 CPUs' "$out/guest.log"
grep -q 'PUSHF_BINDING_JIT_NATIVE_HITS=1' "$out/guest.log"
grep -q 'PUSHF_BINDING_CPU_PASS=3 rounds=16' "$out/guest.log"
grep -q 'PUSHF_BINDING_PROBE_RC=0' "$out/guest.log"
grep -q 'PUSHF_BINDING_GUEST_END' "$out/guest.log"
