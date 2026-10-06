#!/bin/sh
# Test orchestration: product entries and native bridges come from LLVM.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
source=$(realpath "${1:?owned S kernel source required}")
output=$(realpath "${2:?reused S kernel build required}")
result=${3:?raw result directory required}
mkdir -p "$result"
result=$(realpath "$result")
work=$root/.build/tools/s-direct-slot
compiler=$work/compiler
# Diagnose native ABI ambiguity using the native frontend and actual BTF.
# This fixture is a host object read as data by the guest, never kernel code.
clang -O2 -g -mno-sse -mno-sse2 -mno-mmx -mno-red-zone \
    -emit-llvm -c "$root/experiments/s-composed-perf/bitfield-layouts.c" \
    -o "$work/bitfield-layouts.bc"
clang -O2 -g -mno-sse -mno-sse2 -mno-mmx -mno-red-zone \
    -c "$root/experiments/s-composed-perf/bitfield-layouts.c" \
    -o "$work/root/bitfield-layouts.o"
pahole -J "$work/root/bitfield-layouts.o"
clang++ $(llvm-config --cxxflags) -std=c++17 -O2 \
    -I "$root/kernel/tools/lib" "$root/experiments/s-composed-perf/bitfield-abi.cpp" \
    "$root/.build/libbpf-syscall-probe/build/libbpf.a" -lelf -lz -lzstd \
    $(llvm-config --ldflags --system-libs --libs core irreader) \
    -o "$work/bitfield-abi" > "$result/bitfield-abi-build.log" 2>&1
"$work/bitfield-abi" "$work/bitfield-layouts.bc" "$work/root/bitfield-layouts.o" \
    > "$result/bitfield-abi.json"
if [ "${S_BRIDGE_GUEST_ONLY:-0}" = 0 ]; then
if [ "${S_BRIDGE_PROVIDERS_ONLY:-0}" = 0 ]; then
printf '%s\n' 'Rebuilt native bridges and providers with LLVM.' > "$result/build-mode.txt"
export EBPFOS_ROUTE_COHORT=$work/bridge-cohort.txt
printf '%s\n' s_slot_nullable_body s_slot_pointer_return_body s_slot_packed_body s_slot_aggregate_pointer_body > "$EBPFOS_ROUTE_COHORT"
# Recompile the unchanged diagnostic definitions without instrumentation.
# Reuse the current image's bootstrap ABI, rather than another kernel build.
unset EBPFOS_ROUTE_EMIT EBPFOS_ROUTE_TYPED_NATIVE EBPFOS_ROUTE_TYPED_ORACLE
cp "$root/experiments/s-composed-perf/slot-bench.c" "$work/slot-bench.c"
printf '%s\n' 'obj-y := slot-bench.o slot-original.o' \
    "ccflags-y := -I$root/experiments/s-composed-perf -I$source/kernel/ebpfos" \
    'CFLAGS_slot-original.o := -Debpfos_component_call_slot=s_slot_original_call -Debpfos_component_call_slot_rcu=s_slot_original_call_rcu' > "$work/Makefile"
flock /workspaces/.agent-state/locks/kernel-build.lock \
make -C "$source" O="$output" LLVM=1 LD='ld.lld --threads=4' -j4 M="$work" slot-bench.o > "$result/bootstrap-build.log" 2>&1
cp "$work/slot-bench.o" "$work/bridge-native.bc"
# The bootstrap must contain every diagnostic definition, including newly
# added aggregate types. Reuse this output directory and replace the image.
flock /workspaces/.agent-state/locks/kernel-build.lock \
make -C "$source" O="$output" LLVM=1 LD='ld.lld --threads=4' -j4 \
    KBUILD_VMLINUX_OBJS="built-in.a lib/lib.a arch/x86/lib/lib.a $work/slot-bench.o $work/slot-original.o" \
    bzImage > "$result/bootstrap-image-build.log" 2>&1
objcopy --dump-section ".BTF=$work/bridge-bootstrap.btf" "$output/vmlinux" "$work/bridge-bootstrap-elf.tmp"
rm "$work/bridge-bootstrap-elf.tmp"
export EBPFOS_ROUTE_BTF=$work/bridge-bootstrap.btf
export EBPFOS_ROUTE_RUNTIME_BTF=$work/bridge-bootstrap.btf
export EBPFOS_ROUTE_NATIVE_ABI=$work/bridge-native.bc
export EBPFOS_ROUTE_TYPED_ORACLE=1
opt -load-pass-plugin="$compiler/route_entry.so" -passes=ebpfos-route-entry,verify \
    "$work/bridge-native.bc" -o "$work/bridge-contract.bc" > "$result/entries.json"
opt -load-pass-plugin="$compiler/route_binding.so" -passes=ebpfos-route-native-binding,verify \
    "$work/bridge-contract.bc" -o "$work/bridge-contract.bc" > "$result/bindings.json"
# Names and roles are already compiler output. Python supplies only test
# fixture -D options and the guest invocation; it produces no code or IR.
python3 - "$result/bindings.json" "$work/bridge-flags" "$work/root/bridge-roles" <<'PY'
import json, sys
rows = json.load(open(sys.argv[1]))
flags, roles = [], []
for prefix, name in [('SCALAR', 's_slot_nullable_body'), ('POINTER', 's_slot_pointer_return_body'),
                     ('PACKED', 's_slot_packed_body'), ('MIXED', 's_slot_aggregate_pointer_body')]:
    row = rows[name]
    for macro, key in [('CALL','native_call'), ('ORACLE','native_oracle'), ('SLOT','slot'),
                       ('COMPILED','compiled'), ('FALLBACK','fallback')]:
        flags.append('-DS_BRIDGE_'+prefix+'_'+macro+'='+row[key])
    roles.append(str(row['role']))
open(sys.argv[2], 'w').write(' '.join(flags))
open(sys.argv[3], 'w').write(' '.join(roles)+'\n')
PY
cp "$root/experiments/s-composed-perf/bridge-fixture.c" "$work/bridge-fixture.c"
printf '%s\n' 'obj-y := slot-bench.o slot-original.o bridge-fixture.o' \
    "ccflags-y := -I$root/experiments/s-composed-perf -I$source/kernel/ebpfos" \
    'CFLAGS_slot-original.o := -Debpfos_component_call_slot=s_slot_original_call -Debpfos_component_call_slot_rcu=s_slot_original_call_rcu' \
    "CFLAGS_slot-bench.o := -fpass-plugin=$compiler/route_entry.so -fpass-plugin=$compiler/route_binding.so" \
    "CFLAGS_bridge-fixture.o := $(cat "$work/bridge-flags")" > "$work/Makefile"
export EBPFOS_ROUTE_EMIT=1 EBPFOS_ROUTE_TYPED_NATIVE=1
flock /workspaces/.agent-state/locks/kernel-build.lock \
make -C "$source" O="$output" LLVM=1 LD='ld.lld --threads=4' -j4 M="$work" slot-bench.o bridge-fixture.o > "$result/native-build.log" 2>&1
flock /workspaces/.agent-state/locks/kernel-build.lock \
make -C "$source" O="$output" LLVM=1 LD='ld.lld --threads=4' -j4 \
    KBUILD_VMLINUX_OBJS="built-in.a lib/lib.a arch/x86/lib/lib.a $work/slot-bench.o $work/slot-original.o $work/bridge-fixture.o" \
    bzImage > "$result/image-build.log" 2>&1
cp "$output/arch/x86/boot/bzImage" "$work/bzImage"
cp "$output/.config" "$result/kernel.config"
unset EBPFOS_ROUTE_COHORT EBPFOS_ROUTE_EMIT EBPFOS_ROUTE_TYPED_NATIVE
else
printf '%s\n' 'Reused native image and bridges; rebuilt LLVM providers only.' > "$result/build-mode.txt"
fi
export EBPFOS_ROUTE_BTF=$work/bridge-bootstrap.btf
export EBPFOS_ROUTE_RUNTIME_BTF=$work/bridge-bootstrap.btf
export EBPFOS_ROUTE_NATIVE_ABI=$work/bridge-native.bc
for spec in scalar:s_slot_nullable_body pointer:s_slot_pointer_return_body packed:s_slot_packed_body mixed:s_slot_aggregate_pointer_body; do
    kind=${spec%%:*}
    export EBPFOS_ROUTE_SYMBOL=${spec#*:}
    llvm-extract --recursive --func="$EBPFOS_ROUTE_SYMBOL" "$work/bridge-native.bc" -o "$work/bridge-$kind.bc"
    P_X86_TABLE=/workspaces/canonical/20261004-f696333e3/p-source-table.tsv \
    opt -load-pass-plugin="$work/compiler-lifter.so" -passes=p-x86-lower,verify \
        "$work/bridge-$kind.bc" -o "$work/bridge-$kind.bc" > "$result/$kind-lift.log"
    opt -load-pass-plugin="$compiler/route_entry.so" -passes=ebpfos-route-entry,verify \
        "$work/bridge-$kind.bc" -o "$work/bridge-$kind.bc" > "$result/$kind-entry.json"
    opt -load-pass-plugin="$compiler/route_publish.so" -passes=ebpfos-route-publish-entry,verify \
        "$work/bridge-$kind.bc" -o "$work/bridge-$kind.bc" > "$result/$kind-publish.json"
    # The unified production pipeline packs private calls after publication.
    # Wide native C entries remain checked roots, not BPF stack-argument calls.
    opt -load-pass-plugin="$compiler/abi.so" \
        -passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,always-inline,internalize,globaldce,verify \
        -internalize-public-api-list=ebpfos_program,ebpfos_function_entry,ebpfos_entry_license \
        "$work/bridge-$kind.bc" -o "$work/bridge-$kind.bc"
    opt -load-pass-plugin="$compiler/route_publish.so" -passes=ebpfos-route-finalize-maps,verify \
        "$work/bridge-$kind.bc" -o "$work/bridge-$kind.bc"
    opt -load-pass-plugin="$compiler/route_entry.so" -passes=ebpfos-route-validate-entry,verify \
        -disable-output "$work/bridge-$kind.bc" > "$result/$kind-validation.log"
    llc -mtriple=bpf -mcpu=v3 -filetype=obj "$work/bridge-$kind.bc" -o "$work/root/bridge-$kind.o"
    llvm-objdump -dr "$work/root/bridge-$kind.o" > "$result/$kind.disassembly.txt"
done
else
printf '%s\n' 'Reused the published S image and provider objects; only the test driver was rebuilt.' > "$result/build-mode.txt"
fi
gcc -O2 -Wall -Wextra -Werror -pthread -D__EXPORTED_HEADERS__ -I "$root/kernel/tools/lib" \
    -I "$root/kernel/include/uapi" "$root/experiments/s-composed-perf/bridge-run.c" \
    -o "$work/root/bridge-run" "$root/.build/libbpf-syscall-probe/build/libbpf.a" -lelf -lz -lzstd \
    > "$result/driver-build.log" 2>&1
sha256sum "$work/bzImage" "$work/root/bridge-"*.o "$compiler/route_entry.so" \
    "$compiler/route_binding.so" "$compiler/route_publish.so" "$compiler/abi.so" "$work/compiler-lifter.so" \
    "$work/bridge-bootstrap.btf" "$work/bridge-native.bc" > "$result/identities.sha256"
clang --version > "$result/compiler.txt"
cp "$work/root/init" "$work/bridge-init-previous"
trap 'cp "$work/bridge-init-previous" "$work/root/init"' EXIT
cat > "$work/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t devtmpfs devtmpfs /dev
echo "S_BRIDGE_KERNEL $(/bin/busybox uname -a)"
echo "S_BRIDGE_CLOCK $(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
/bin/busybox dmesg -n 1
/bridge-run $(/bin/busybox cat /bridge-roles)
status=$?
echo "S_BRIDGE_CLOCK_END $(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
echo "S_BRIDGE_GUEST_EXIT status=$status"
/bin/busybox dmesg
/bin/busybox sleep 2
/bin/busybox reboot -f
INIT
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) | gzip -1 > "$work/initramfs.gz"
set +e
flock /workspaces/.agent-state/locks/kvm.lock \
timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2G \
    -kernel "$work/bzImage" -initrd "$work/initramfs.gz" \
    -append 'console=ttyS0 panic=-1 kunit.enable=0 clocksource=hpet' \
    -nographic -no-reboot > "$result/console.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" > "$result/qemu-exit.txt"
test "$status" -eq 0
rg -q '^S_BRIDGE_GUEST_EXIT status=0' "$result/console.log"
rg -q '^S_BRIDGE_TIMING_PASS ' "$result/console.log"
rg -q '^S_BRIDGE_REBIND_PASS' "$result/console.log"
rg '^S_BRIDGE_(MODEL_DEPTH|MODEL_BITFIELD|MODEL_ALIGNMENT|COMPARE|PASS|TIMING_PASS|REBIND|GUEST_EXIT)' "$result/console.log"
python3 "$root/experiments/s-composed-perf/summarize-bridge.py" "$result/console.log" > "$result/timing.txt"
cat "$result/timing.txt"
