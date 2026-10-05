#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Link I's actual checked-context units and run S's unchanged native ABI oracle.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
image=$(realpath "${1:?existing S diagnostic image required}")
native=$(realpath "${2:?matching slot-bench Kbuild bitcode required}")
btf=$(realpath "${3:?matching image BTF required}")
result=$(realpath -m "${4:?raw result directory required}")
entry_variant=${LK_ENTRY_VARIANT:-native-context}
case "$entry_variant" in
    native-context) symbol=s_slot_aggregate_body; oracle=wide; runner_flag=
        fault_source=$root/experiments/i-indirect/typed-entry/wide-fault.c ;;
    pointer-storage) symbol=s_slot_pointer_return_body; oracle=pointer; runner_flag=-DLK_POINTER_ENTRY
        fault_source=$root/experiments/lk-component-linker/pointer-storage-fault.c ;;
    *) echo "unknown diagnostic entry variant: $entry_variant" >&2; exit 1 ;;
esac
work=$root/.build/lk-component-linker/$entry_variant/guest
compiler=${LK_ENTRY_COMPILER:-$root/.build/i-indirect/typed-live}
linker=$root/.build/lk-component-linker/link
abi=$root/.build/r-de109-route/compiler/abi.so
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/proc" "$work/root/sys" "$result"
llvm-extract --recursive --func="$symbol" "$native" -o "$work/source.bc"
P_X86_TABLE=/workspaces/canonical/20261004-f696333e3/p-source-table.tsv \
opt -load-pass-plugin="$root/.build/i-indirect/loader-frozen/lifter.so" -passes=p-x86-lower,verify \
    "$work/source.bc" -o "$work/source.bc" > "$result/lifter.log" 2>&1
# Derive the diagnostic group and contracts in C++. Its census seed is I's
# recorded fixture admission, not an asserted new cohort admission.
printf '{"components":[]}\n' > "$work/empty-manifest.json"
printf 'function\tfirst_failure_stage\tfirst_failure\tpending_stage\n%s\t\t\tsubstitute\n' "$symbol" > "$work/diagnostic-coverage.tsv"
printf 'function\tunit\n%s\tsource.bc\n' "$symbol" > "$work/units.tsv"
"$linker" --manifest "$work/empty-manifest.json" --coverage "$work/diagnostic-coverage.tsv" \
    --units "$work/units.tsv" --derive-cut-components --image-btf "$btf" \
    --cut-manifest-out "$work/manifest.json" --plan-out "$result/cut-plan.json" \
    > "$result/cut-plan.log" 2>&1
clang -O1 -g -fno-eliminate-unused-debug-types -emit-llvm -c "$fault_source" -o "$work/fault.bc"
export EBPFOS_ROUTE_BTF="$btf" EBPFOS_ROUTE_NATIVE_ABI="$native"
export EBPFOS_ROUTE_SYMBOL="$symbol"
unset EBPFOS_ROUTE_COHORT
for variant in source fault; do
    opt -load-pass-plugin="$compiler/route_entry.so" -passes=ebpfos-route-entry,verify \
        "$work/$variant.bc" -o "$work/$variant.bc" > "$result/$variant-entry.json"
    opt -load-pass-plugin="$compiler/route_publish.so" -passes=ebpfos-route-publish-entry,verify \
        "$work/$variant.bc" -o "$work/$variant.bc" > "$result/$variant-program.json"
    printf 'function\tunit\n%s\t%s.bc\n' "$symbol" "$variant" > "$work/units.tsv"
    "$linker" --manifest "$work/manifest.json" --component "cut:$symbol" \
        --units "$work/units.tsv" --compiled-entries --out "$work/linked.bc" \
        --graph "$result/$variant-calls.tsv" --layout "$result/$variant-layout.tsv" \
        --entries-out "$result/$variant-entries.tsv" --entry-pairs-out "$result/$variant-pairs.tsv" \
        --public-api-out "$result/$variant-public.tsv" > "$result/$variant-link.log" 2>&1
    public=$(awk -F '\t' 'NR>1 {if (n++) printf ","; printf "%s", $1}' "$result/$variant-public.tsv")
    opt -load-pass-plugin="$abi" \
        -passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,internalize,globaldce,verify \
        -internalize-public-api-list="$public" "$work/linked.bc" -o "$work/linked.bc"
    opt -load-pass-plugin="$compiler/route_publish.so" -passes=ebpfos-route-finalize-maps,verify \
        "$work/linked.bc" -o "$work/linked.bc"
    opt -load-pass-plugin="$root/.build/lk-component-linker/subprograms.so" \
        -passes=ebpfos-component-subprograms,verify "$work/linked.bc" -o "$work/linked.bc"
    opt -load-pass-plugin="$compiler/route_entry.so" -passes=ebpfos-route-validate-entry,verify \
        -disable-output "$work/linked.bc" > "$result/$variant-abi-validation.log" 2>&1
    llc -mtriple=bpf -mcpu=v3 -filetype=obj "$work/linked.bc" -o "$work/root/$variant.o"
    "$linker" --manifest "$work/manifest.json" --component "cut:$symbol" \
        --linked-object "$work/root/$variant.o" --entry-pairs "$result/$variant-pairs.tsv" \
        --image-btf "$btf" --plan-out "$result/$variant-object-plan.json" \
        > "$result/$variant-object-plan.log" 2>&1
    cp "$work/root/$variant.o" "$result/$variant.o"
done
gcc -O2 -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ $runner_flag -I "$root/kernel/tools/lib" \
    -I "$root/kernel/include/uapi" "$root/experiments/lk-component-linker/native-context-run.c" \
    -o "$work/root/wide-run" "$root/.build/libbpf-syscall-probe/build/libbpf.a" -lelf -lz -lzstd
cp /bin/busybox "$work/root/bin/busybox"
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
echo "LK_NATIVE_CONTEXT_KERNEL $(/bin/busybox uname -a)"
/wide-run /source.o /fault.o
status=$?
echo "LK_NATIVE_CONTEXT_GUEST_EXIT status=$status"
/bin/busybox sleep 1
/bin/busybox reboot -f
INIT
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc 2> "$result/cpio.log") |
    gzip -1 > "$work/initramfs.gz"
sha256sum "$image" "$btf" "$native" "$result/source.o" "$result/fault.o" \
    "$compiler/route_entry.so" "$compiler/route_publish.so" "$abi" "$linker" \
    "$root/.build/lk-component-linker/subprograms.so" > "$result/identities.sha256"
clang --version > "$result/compiler.txt"
timeout 90 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G \
    -kernel "$image" -initrd "$work/initramfs.gz" \
    -append 'console=ttyS0 panic=-1 kunit.enable=0 nokaslr' \
    -nographic -no-reboot > "$result/console.log" 2>&1
rg -q '^LK_NATIVE_CONTEXT_GUEST_EXIT status=0' "$result/console.log"
rg "^I_$(printf '%s' "$oracle" | tr '[:lower:]' '[:upper:]')_(ADMITTED|PASS)" "$result/console.log"
rm -rf "$work/root"
rm -f "$work/initramfs.gz" "$work/linked.bc"
echo "LK_NATIVE_CONTEXT_DONE programs_loaded=4 fixture_sources=1 busybox_composed=0 per_call_cost=unmeasured"
