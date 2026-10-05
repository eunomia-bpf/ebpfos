#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# The provider is compiled from S's untouched Kbuild ABI oracle.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
image=$(realpath "${1:?S diagnostic bzImage required}")
native=$(realpath "${2:?matching slot-bench Kbuild bitcode required}")
btf=$(realpath "${3:?matching extracted vmlinux required}")
result=${4:?raw result directory required}
mkdir -p "$result"
result=$(realpath "$result")
work=$root/.build/i-indirect/typed-guest/wide
compiler=$root/.build/i-indirect/typed-live
abi=$root/.build/r-de109-route/compiler/abi.so
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/proc" "$work/root/sys"
llvm-extract --recursive --func=s_slot_aggregate_body "$native" -o "$work/source.bc"
P_X86_TABLE=/workspaces/canonical/20261004-f696333e3/p-source-table.tsv \
opt -load-pass-plugin="$root/.build/i-indirect/loader-frozen/lifter.so" -passes=p-x86-lower,verify \
    "$work/source.bc" -o "$work/source.bc" > "$result/lifter.log"
clang -O1 -g -emit-llvm -c "$root/experiments/i-indirect/typed-entry/wide-fault.c" -o "$work/fault.bc"
export EBPFOS_ROUTE_BTF="$btf" EBPFOS_ROUTE_NATIVE_ABI="$native"
export EBPFOS_ROUTE_SYMBOL=s_slot_aggregate_body
unset EBPFOS_ROUTE_COHORT
for variant in source fault; do
    opt -load-pass-plugin="$compiler/route_entry.so" -passes=ebpfos-route-entry,verify \
        "$work/$variant.bc" -o "$work/$variant.bc" > "$result/$variant-entry.json"
    opt -load-pass-plugin="$compiler/route_publish.so" -passes=ebpfos-route-publish-entry,verify \
        "$work/$variant.bc" -o "$work/$variant.bc" > "$result/$variant-program.json"
    opt -load-pass-plugin="$abi" \
        -passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,internalize,globaldce,verify \
        -internalize-public-api-list=ebpfos_program,ebpfos_entry_license \
        "$work/$variant.bc" -o "$work/$variant.bc"
    opt -load-pass-plugin="$compiler/route_publish.so" -passes=ebpfos-route-finalize-maps,verify \
        "$work/$variant.bc" -o "$work/$variant.bc"
    opt -load-pass-plugin="$compiler/route_entry.so" -passes=ebpfos-route-validate-entry,verify \
        -disable-output "$work/$variant.bc" > "$result/$variant-abi-validation.log"
    llc -mtriple=bpf -mcpu=v3 -filetype=obj "$work/$variant.bc" -o "$work/root/$variant.o"
    cp "$work/root/$variant.o" "$result/$variant.o"
    llvm-objdump -dr "$work/root/$variant.o" > "$result/$variant.disassembly.txt"
done
gcc -O2 -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ -I "$root/kernel/tools/lib" \
    -I "$root/kernel/include/uapi" "$root/experiments/i-indirect/typed-entry/wide-run.c" \
    -o "$work/root/wide-run" "$root/.build/libbpf-syscall-probe/build/libbpf.a" -lelf -lz -lzstd
cp /bin/busybox "$work/root/bin/busybox"
ln -sf busybox "$work/root/bin/sh"
ldd "$work/root/wide-run" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
    mkdir -p "$work/root$(dirname "$lib")"
    cp -L "$lib" "$work/root$lib"
done
cat > "$work/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
echo "I_WIDE_KERNEL $(/bin/busybox uname -a)"
/wide-run /source.o /fault.o
status=$?
echo "I_WIDE_GUEST_EXIT status=$status"
/bin/busybox sleep 2
/bin/busybox reboot -f
INIT
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) | gzip -1 > "$work/initramfs.gz"
sha256sum "$image" "$btf" "$native" "$result/source.o" "$result/fault.o" \
    "$compiler/route_entry.so" "$compiler/route_publish.so" "$abi" > "$result/identities.sha256"
clang --version > "$result/compiler.txt"
set +e
timeout 90 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G \
    -kernel "$image" -initrd "$work/initramfs.gz" \
    -append 'console=ttyS0 panic=-1 kunit.enable=0 nokaslr' \
    -nographic -no-reboot > "$result/console.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" > "$result/qemu-exit.txt"
test "$status" -eq 0
rg -q '^I_WIDE_GUEST_EXIT status=0' "$result/console.log"
rg '^I_WIDE_(KERNEL|ADMITTED|PASS|GUEST_EXIT)' "$result/console.log"
