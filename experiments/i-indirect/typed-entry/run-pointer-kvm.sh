#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Reuse S's diagnostic image; all new provider code is produced by LLVM passes.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
image=$(realpath "${1:?S diagnostic bzImage required}")
native=$(realpath "${2:?S diagnostic slot-bench Kbuild bitcode required}")
result=${3:?raw result directory required}
mkdir -p "$result"
result=$(realpath "$result")
work=$root/.build/i-indirect/typed-guest/pointer
compiler=$root/.build/i-indirect/typed-live
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/proc" "$work/root/sys"
cp "$image" "$work/bzImage"
cp "$native" "$work/native.bc"
sh "$root/kernel/scripts/extract-vmlinux" "$work/bzImage" > "$work/vmlinux"
llvm-extract --recursive --func=s_slot_pointer_return_body "$work/native.bc" -o "$work/source.bc"
# The normal generic lifter removes native target/tracing attributes before
# BPF codegen; it does not change this fixture's source body.
P_X86_TABLE=/workspaces/canonical/20261004-f696333e3/p-source-table.tsv \
opt -load-pass-plugin="$root/.build/i-indirect/loader-frozen/lifter.so" -passes=p-x86-lower,verify \
    "$work/source.bc" -o "$work/source.bc" > "$result/lifter.log"
export EBPFOS_ROUTE_BTF="$work/vmlinux" EBPFOS_ROUTE_NATIVE_ABI="$work/native.bc"
export EBPFOS_ROUTE_SYMBOL=s_slot_pointer_return_body
unset EBPFOS_ROUTE_COHORT
opt -load-pass-plugin="$compiler/route_entry.so" -passes=ebpfos-route-entry,verify \
    "$work/source.bc" -o "$work/entry.bc" > "$result/entry.json"
opt -load-pass-plugin="$compiler/route_publish.so" -passes=ebpfos-route-publish-entry,verify \
    "$work/entry.bc" -o "$work/provider.bc" > "$result/program.json"
opt -passes=always-inline,internalize,globaldce,verify \
    -internalize-public-api-list=ebpfos_program,ebpfos_entry_license \
    "$work/provider.bc" -o "$work/provider.bc"
opt -load-pass-plugin="$compiler/route_publish.so" -passes=ebpfos-route-finalize-maps,verify \
    "$work/provider.bc" -o "$work/provider.bc"
opt -load-pass-plugin="$compiler/route_entry.so" -passes=ebpfos-route-validate-entry,verify \
    -disable-output "$work/provider.bc" > "$result/abi-validation.log"
llc -mtriple=bpf -mcpu=v3 -filetype=obj "$work/provider.bc" -o "$work/root/provider.o"
cp "$work/root/provider.o" "$result/provider.o"
llvm-objdump -dr "$work/root/provider.o" > "$result/provider.disassembly.txt"
# A separate synthetic provider tests status independently of a typed pointer.
clang -O1 -g -emit-llvm -c "$root/experiments/i-indirect/typed-entry/pointer-fault.c" -o "$work/fault.bc"
opt -load-pass-plugin="$compiler/route_entry.so" -passes=ebpfos-route-entry,verify \
    "$work/fault.bc" -o "$work/fault.bc" > "$result/fault-entry.json"
opt -load-pass-plugin="$compiler/route_publish.so" -passes=ebpfos-route-publish-entry,verify \
    "$work/fault.bc" -o "$work/fault.bc" > "$result/fault-program.json"
opt -passes=internalize,globaldce,verify -internalize-public-api-list=ebpfos_program,ebpfos_entry_license \
    "$work/fault.bc" -o "$work/fault.bc"
opt -load-pass-plugin="$compiler/route_publish.so" -passes=ebpfos-route-finalize-maps,verify \
    "$work/fault.bc" -o "$work/fault.bc"
llc -mtriple=bpf -mcpu=v3 -filetype=obj "$work/fault.bc" -o "$work/root/fault.o"
cp "$work/root/fault.o" "$result/fault.o"
gcc -O2 -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ -I "$root/kernel/tools/lib" \
    -I "$root/kernel/include/uapi" "$root/experiments/i-indirect/typed-entry/pointer-run.c" \
    -o "$work/root/pointer-run" "$root/.build/libbpf-syscall-probe/build/libbpf.a" -lelf -lz -lzstd
cp /bin/busybox "$work/root/bin/busybox"
ln -sf busybox "$work/root/bin/sh"
ldd "$work/root/pointer-run" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
    mkdir -p "$work/root$(dirname "$lib")"
    cp -L "$lib" "$work/root$lib"
done
cat > "$work/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
echo "I_POINTER_KERNEL $(/bin/busybox uname -a)"
/pointer-run /provider.o /fault.o
status=$?
echo "I_POINTER_GUEST_EXIT status=$status"
/bin/busybox sleep 2
/bin/busybox reboot -f
INIT
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) | gzip -1 > "$work/initramfs.gz"
sha256sum "$work/bzImage" "$work/vmlinux" "$work/native.bc" "$result/provider.o" "$result/fault.o" \
    "$compiler/route_entry.so" "$compiler/route_publish.so" > "$result/identities.sha256"
clang --version > "$result/compiler.txt"
set +e
timeout 90 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G \
    -kernel "$work/bzImage" -initrd "$work/initramfs.gz" \
    -append 'console=ttyS0 panic=-1 kunit.enable=0 nokaslr' \
    -nographic -no-reboot > "$result/console.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" > "$result/qemu-exit.txt"
test "$status" -eq 0
rg -q '^I_POINTER_GUEST_EXIT status=0' "$result/console.log"
rg '^I_POINTER_(KERNEL|ADMITTED|PASS|GUEST_EXIT)' "$result/console.log"
