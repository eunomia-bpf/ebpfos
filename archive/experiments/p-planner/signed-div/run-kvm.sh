#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
out=${1:?results directory required}
image=${2:-$root/.build/kernel-x86_64/arch/x86/boot/bzImage}
mkdir -p "$out/rootfs/bin" "$out/rootfs/dev" "$out/rootfs/proc" "$out/rootfs/sys"
out=$(CDPATH='' cd -- "$out" && pwd)
clang++-18 -std=c++17 -fPIC -shared "$root/tools/componentizer/plan/x86_ir_pass.cpp" \
	-o "$out/pass.so" $(llvm-config --cxxflags --ldflags --libs core passes)
clang-18 -O1 -S -emit-llvm "$root/experiments/p-planner/signed-div/probe.bpf.c" \
	-o "$out/input.ll"
P_X86_TABLE="$root/experiments/p-planner/koperations-round-8/lowering-table.tsv" \
	opt -load-pass-plugin="$out/pass.so" -passes=p-x86-lower,verify -S \
	"$out/input.ll" -o "$out/lowered.ll" 2> "$out/lower.log"
llc -mtriple=bpf -mcpu=v3 -filetype=obj "$out/lowered.ll" -o "$out/rootfs/probe.bpf.o"
cc -O2 -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
	"$root/experiments/p-planner/signed-div/probe.c" -o "$out/rootfs/probe" \
	-l:libbpf.so.1 -lelf -lz
cp /bin/busybox "$out/rootfs/bin/busybox"
ldd "$out/rootfs/probe" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
	mkdir -p "$out/rootfs$(dirname "$lib")"
	cp -L "$lib" "$out/rootfs$lib"
done
cat > "$out/rootfs/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t devtmpfs devtmpfs /dev
printf 'SIGNED_DIV_GUEST_BEGIN\n'
/probe
printf 'SIGNED_DIV_PROBE_RC=%s\n' "$?"
printf 'SIGNED_DIV_GUEST_END\n'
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
python3 "$root/tools/kvm_guest/__init__.py" --timeout 240 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2048 \
	-device isa-debug-exit,iobase=0xf4,iosize=0x04 -kernel "$image" \
	-initrd "$out/initramfs.cpio.gz" -append 'console=ttyS0 init=/init panic=-1' \
	-nographic -no-reboot > "$out/guest.log" 2>&1
qemu_rc=$?
set -e
printf '%s\n' "$qemu_rc" > "$out/qemu-exit-code.txt"
grep -q '^VERIFIER_ACCEPTED' "$out/guest.log"
grep -q '^SIGNED_DIV_PASS' "$out/guest.log"
grep -q '^SIGNED_DIV_PROBE_RC=0' "$out/guest.log"
grep -q '^SIGNED_DIV_GUEST_END' "$out/guest.log"
