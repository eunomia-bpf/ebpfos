#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Compile actual x86 LLVM intrinsic calls with the C++ lifter, then execute.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
out=${1:?result directory required}
image=${2:?matching kernel image required}
plugin=${3:?C++ P plugin required}
mkdir -p "$out"
out=$(CDPATH='' cd -- "$out" && pwd)
image=$(realpath "$image")
plugin=$(realpath "$plugin")
mkdir -p "$out/data" "$out/rootfs/bin" "$out/rootfs/objects" "$out/rootfs/dev"
P_X86_KOP_DATA_OUT="$out/data" opt -load-pass-plugin="$plugin" \
  -passes=p-x86-koperation-data,verify -disable-output /dev/null > "$out/data.log" 2>&1
cc -std=gnu11 -O2 -Wall -Wextra -Werror -I "$out/data" \
  -I "$root/kernel/tools/include" -I "$root/kernel/tools/include/uapi" \
  -I "$root/kernel/tools/lib" "$root/experiments/p-planner/kop-opcodes/intrinsic-runner.c" \
  -o "$out/rootfs/bin/runner" -l:libbpf.so.1 -lelf -lz
python3 "$root/tools/compiler.py" plan koperation-image-ids "$image" \
  "$out/data/btf-bindings.tsv" > "$out/ids.tsv" 2> "$out/ids.log"
tab=$(printf '\t')
while IFS="$tab" read -r name id; do
  upper=$(printf '%s' "$name" | tr '[:lower:]' '[:upper:]')
  export "P_X86_KOP_${upper}_BTF_ID=$id"
done < "$out/ids.tsv"
clang -O2 -g -mclflushopt -mclwb -mrdseed -emit-llvm -I "$root/kernel/tools/lib" \
  -c "$root/experiments/p-planner/kop-opcodes/intrinsic-fixture.c" \
  -o "$out/source.bc"
: > "$out/table.tsv"
P_X86_TABLE="$out/table.tsv" opt -load-pass-plugin="$plugin" \
  -passes=p-x86-lower,verify "$out/source.bc" -o "$out/lowered.bc" > "$out/lower.log" 2>&1
llc -march=bpf -O2 -filetype=obj "$out/lowered.bc" \
  -o "$out/rootfs/objects/intrinsic.o" > "$out/codegen.log" 2>&1
cp "$out/rootfs/objects/intrinsic.o" "$out/intrinsic.o"
cp "$out/rootfs/bin/runner" "$out/runner"
cp /bin/busybox "$out/rootfs/bin/busybox"
ldd "$out/rootfs/bin/runner" |
awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
  mkdir -p "$out/rootfs$(dirname "$lib")"
  cp -L "$lib" "$out/rootfs$lib"
done
mkdir -p "$out/rootfs/proc" "$out/rootfs/sys"
cat > "$out/rootfs/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/runner /objects/intrinsic.o
echo INTRINSIC_RUN_RC=$?
/bin/busybox reboot -f
INIT
chmod +x "$out/rootfs/init"
test -e "$out/rootfs/dev/console" || mknod "$out/rootfs/dev/console" c 5 1
test -e "$out/rootfs/dev/null" || mknod "$out/rootfs/dev/null" c 1 3
(cd "$out/rootfs" && find . -print | cpio -o -H newc 2> "$out/cpio.log" |
  gzip -1 > "$out/initramfs.cpio.gz")
sha256sum "$image" > "$out/image.sha256"
python3 "$root/tools/kvm_guest/__init__.py" --timeout 240 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2048 \
  -kernel "$image" -initrd "$out/initramfs.cpio.gz" \
  -append 'console=ttyS0 init=/init panic=-1' -nographic -no-reboot > "$out/guest.log" 2>&1
rg -q 'smp: Brought up 1 node, 4 CPUs' "$out/guest.log"
rg -q 'INTRINSIC_PASS executions=64' "$out/guest.log"
rg -q 'INTRINSIC_RUN_RC=0' "$out/guest.log"
