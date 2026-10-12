#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
out=${1:?results directory required}
image=${2:-$root/.build/kernel-x86_64/arch/x86/boot/bzImage}
mkdir -p "$out"
out=$(CDPATH='' cd -- "$out" && pwd)
mkdir -p "$out/rootfs/bin" "$out/rootfs/dev" "$out/rootfs/proc" "$out/rootfs/sys"
cc -std=c11 -O2 -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
	-o "$out/rootfs/bin/probe" "$root/experiments/p-planner/kop-xadd64/probe.c" \
	-l:libbpf.so.1 -lelf -lz -pthread
cc -std=c11 -O2 -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
	-o "$out/rootfs/bin/probe-family" \
	"$root/experiments/p-planner/kop-xadd64/probe-family.c" \
	-l:libbpf.so.1 -lelf -lz
cc -std=c11 -O2 -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
	-o "$out/rootfs/bin/probe-bit" \
	"$root/experiments/p-planner/kop-xadd64/probe-bit.c" \
	-l:libbpf.so.1 -lelf -lz
cc -std=c11 -O2 -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
	-o "$out/rootfs/bin/probe-barrier" \
	"$root/experiments/p-planner/kop-xadd64/probe-barrier.c" \
	-l:libbpf.so.1 -lelf -lz
cc -std=c11 -O2 -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
	-o "$out/rootfs/bin/probe-tzcnt" \
	"$root/experiments/p-planner/kop-xadd64/probe-tzcnt.c" \
	-l:libbpf.so.1 -lelf -lz
cc -std=c11 -O2 -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
	-o "$out/rootfs/bin/probe-load32" \
	"$root/experiments/p-planner/kop-xadd64/probe-load32.c" \
	-l:libbpf.so.1 -lelf -lz
cc -std=c11 -O2 -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
	-o "$out/rootfs/bin/probe-current" \
	"$root/experiments/p-planner/kop-xadd64/probe-current.c" \
	-l:libbpf.so.1 -lelf -lz
cc -std=c11 -O2 -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
	-o "$out/rootfs/bin/probe-cmp-mask" \
	"$root/experiments/p-planner/kop-xadd64/probe-cmp-mask.c" \
	-l:libbpf.so.1 -lelf -lz
cp /bin/busybox "$out/rootfs/bin/busybox"
ldd "$out/rootfs/bin/probe" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
	mkdir -p "$out/rootfs$(dirname "$lib")"
	cp -L "$lib" "$out/rootfs$lib"
done
cat > "$out/rootfs/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t devtmpfs devtmpfs /dev
echo P_KOP_GUEST_BEGIN
/bin/busybox uname -a
/bin/probe
rc=$?
echo P_KOP_PROBE_RC=$rc
/bin/probe-family
family_rc=$?
echo P_KOP_FAMILY_RC=$family_rc
/bin/probe-bit
bit_rc=$?
echo P_KOP_BIT_RC=$bit_rc
/bin/probe-barrier
barrier_rc=$?
echo P_KOP_BARRIER_RC=$barrier_rc
/bin/probe-tzcnt
tzcnt_rc=$?
echo P_KOP_TZCNT_RC=$tzcnt_rc
/bin/probe-load32
load32_rc=$?
echo P_KOP_LOAD32_RC=$load32_rc
/bin/probe-current
current_rc=$?
echo P_KOP_CURRENT_RC=$current_rc
/bin/probe-cmp-mask
cmp_mask_rc=$?
echo P_KOP_CMP_MASK_RC=$cmp_mask_rc
echo P_KOP_GUEST_END
/bin/busybox sync
/bin/busybox devmem 0xf4 8 0 2>/dev/null || true
/bin/busybox poweroff -f
INIT
chmod +x "$out/rootfs/init"
test -e "$out/rootfs/dev/console" || mknod "$out/rootfs/dev/console" c 5 1
test -e "$out/rootfs/dev/null" || mknod "$out/rootfs/dev/null" c 1 3
(cd "$out/rootfs" && find . -print | cpio -o -H newc 2> "$out/cpio.log" | gzip -1 > "$out/initramfs.cpio.gz")
git -C "$root/kernel" rev-parse HEAD > "$out/kernel-head.txt"
sha256sum "$image" > "$out/kernel-image.sha256"
set +e
python3 "$root/tools/kvm_guest.py" --timeout 240 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2048 \
	-device isa-debug-exit,iobase=0xf4,iosize=0x04 -kernel "$image" \
	-initrd "$out/initramfs.cpio.gz" -append 'console=ttyS0 init=/init panic=-1' \
	-nographic -no-reboot > "$out/guest.log" 2>&1
qemu_rc=$?
set -e
echo "$qemu_rc" > "$out/qemu-exit-code.txt"
grep -q 'P_KOP_PROBE_RC=0' "$out/guest.log"
grep -q 'P_KOP_FAMILY_RC=0' "$out/guest.log"
grep -q 'P_KOP_BIT_RC=0' "$out/guest.log"
grep -q 'P_KOP_BARRIER_RC=0' "$out/guest.log"
grep -q 'P_KOP_TZCNT_RC=0' "$out/guest.log"
grep -q 'P_KOP_LOAD32_RC=0' "$out/guest.log"
grep -q 'P_KOP_CURRENT_RC=0' "$out/guest.log"
grep -q 'P_KOP_CMP_MASK_RC=0' "$out/guest.log"
grep -q 'P_KOP_GUEST_END' "$out/guest.log"
