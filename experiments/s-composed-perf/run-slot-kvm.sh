#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
source=$(realpath "${1:?owned kernel snapshot required}")
output=$(realpath "${2:?reused kernel build directory required}")
result=${3:?raw result directory required}
mkdir -p "$result"
result=$(realpath "$result")
work=$root/.build/tools/s-direct-slot
runtime=${S_SLOT_RUNTIME_DIR:-$root/kernel/kernel/ebpfos}
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/proc" "$work/root/sys"
# Copy complete files; no source/IR text instrumentation or product generator.
for file in executor_root.c executor_root.h component_entry.c admission.c step_scope.c step_scope.h function_route.c typed_entry.c typed_args.c; do
    test -f "$runtime/$file" || continue
    cmp -s "$runtime/$file" "$source/kernel/ebpfos/$file" ||
        cp "$runtime/$file" "$source/kernel/ebpfos/$file"
done
# Reuse the stock BTF decoder implementation, not a verifier variant.
btf_source=${S_SLOT_BTF_FILE:-$root/kernel/kernel/bpf/btf.c}
cmp -s "$btf_source" "$source/kernel/bpf/btf.c" ||
    cp "$btf_source" "$source/kernel/bpf/btf.c"
# The snapshot uses this variant's existing generic Kbuild file. Step scope
# now participates in the direct entry; copy the complete committed file.
kbuild=${S_SLOT_KBUILD_FILE:-$runtime/Makefile}
cmp -s "$kbuild" "$source/kernel/ebpfos/Makefile" ||
    cp "$kbuild" "$source/kernel/ebpfos/Makefile"
cmp -s "$root/kernel/include/linux/ebpfos_entry.h" "$source/include/linux/ebpfos_entry.h" ||
    cp "$root/kernel/include/linux/ebpfos_entry.h" "$source/include/linux/"
cmp -s "$root/kernel/include/linux/ebpfos_typed.h" "$source/include/linux/ebpfos_typed.h" ||
    cp "$root/kernel/include/linux/ebpfos_typed.h" "$source/include/linux/"
# The direct path shares the existing stock callback bodies, now link-visible.
bpf_header=${S_SLOT_BPF_HEADER:-$root/kernel/include/linux/bpf.h}
cmp -s "$bpf_header" "$source/include/linux/bpf.h" ||
    cp "$bpf_header" "$source/include/linux/bpf.h"
cmp -s "$root/kernel/kernel/bpf/trampoline.c" "$source/kernel/bpf/trampoline.c" ||
    cp "$root/kernel/kernel/bpf/trampoline.c" "$source/kernel/bpf/"
arch_jit=${S_SLOT_ARCH_JIT_FILE:-$root/kernel/arch/x86/net/bpf_jit_comp.c}
cmp -s "$arch_jit" "$source/arch/x86/net/bpf_jit_comp.c" ||
    cp "$arch_jit" "$source/arch/x86/net/bpf_jit_comp.c"
cmp -s "$root/experiments/s-composed-perf/slot-bench.c" "$work/slot-bench.c" ||
    cp "$root/experiments/s-composed-perf/slot-bench.c" "$work/"
# Same-image control: compile the actual prior generic runtime unchanged,
# with a compiler symbol rename. No parsing or rewriting of source/IR.
git -C "$root/kernel" show 71f4446a9:kernel/ebpfos/component_entry.c > "$work/slot-original.c.tmp"
if ! cmp -s "$work/slot-original.c.tmp" "$work/slot-original.c"; then
    cp "$work/slot-original.c.tmp" "$work/slot-original.c"
fi
printf '%s\n' 'obj-y := slot-bench.o slot-original.o' \
    "ccflags-y := -I$root/experiments/s-composed-perf -I$source/kernel/ebpfos" \
    'CFLAGS_slot-original.o := -Debpfos_component_call_slot=s_slot_original_call -Debpfos_component_call_slot_rcu=s_slot_original_call_rcu' > "$work/Makefile.tmp"
cmp -s "$work/Makefile.tmp" "$work/Makefile" || cp "$work/Makefile.tmp" "$work/Makefile"
make -C "$source" O="$output" LLVM=1 M="$work" slot-bench.o slot-original.o > "$result/fixture-build.log" 2>&1
make -C "$source" O="$output" LLVM=1 -j4 \
    KBUILD_VMLINUX_OBJS="built-in.a lib/lib.a arch/x86/lib/lib.a $work/slot-bench.o $work/slot-original.o" \
    bzImage > "$result/image-build.log" 2>&1
cp "$output/arch/x86/boot/bzImage" "$work/bzImage"
cp "$output/.config" "$result/kernel.config"
sha256sum "$work/bzImage" > "$result/image.sha256"
clang --version > "$result/compiler.txt"
for mode in provider linked hold next parent recursive step-subprogram aggregate typed-aggregate typed-pointer typed-scalar typed-zero typed-tail pointer-result-negative pointer-return pointer-return-stack pointer-return-forged pointer-return-wrong pointer-return-stale pointer-channel-wrong pointer-channel-ambiguous pointer-channel-undeclared export export-hold export-next export-fault context-hold context-next context-fault owned-return owned-omit owned-fault owned-recapture owned-step owned-hold owned-borrowed owned-leak owned-wrong-map owned-wrong-map-fault nullable nonnull nullable-unchecked nullable-caller; do
    case "$mode" in
        pointer-channel-wrong) flags='-DS_SLOT_POINTER_RETURN -DS_SLOT_POINTER_RETURN_SAME_MAP -DS_SLOT_POINTER_RETURN_WRONG_TYPE' ;;
        pointer-channel-ambiguous) flags='-DS_SLOT_POINTER_RETURN -DS_SLOT_POINTER_RETURN_SAME_MAP -DS_SLOT_POINTER_RETURN_AMBIGUOUS' ;;
        pointer-channel-undeclared) flags='-DS_SLOT_POINTER_RETURN -DS_SLOT_POINTER_RETURN_SAME_MAP -DS_SLOT_POINTER_RETURN_UNDECLARED' ;;
        nullable) flags=-DS_SLOT_NULLABLE ;;
        nullable-caller) flags='-DS_SLOT_NULLABLE -DS_SLOT_NULLABLE_CALLER' ;;
        nullable-unchecked) flags='-DS_SLOT_NULLABLE -DS_SLOT_NULLABLE_UNCHECKED' ;;
        nonnull) flags='-DS_SLOT_NULLABLE -DS_SLOT_NONNULL' ;;
        provider) flags=-DS_SLOT_RAW_TAIL ;;
        linked) flags=-DS_SLOT_LINKED ;;
        hold) flags=-DS_SLOT_HOLD_BODY ;;
        next) flags=-DS_SLOT_REPLACEMENT ;;
        parent) flags=-DS_SLOT_PARENT ;;
        recursive) flags=-DS_SLOT_RECURSION ;;
        step-subprogram) flags=-DS_SLOT_STEP_SUBPROGRAM ;;
        aggregate) flags=-DS_SLOT_AGGREGATE ;;
        typed-aggregate) flags='-DS_SLOT_AGGREGATE -DS_SLOT_TYPED_AGGREGATE' ;;
        typed-pointer) flags=-DS_SLOT_TYPED_POINTER ;;
        typed-scalar) flags=-DS_SLOT_TYPED_SCALAR ;;
        typed-zero) flags=-DS_SLOT_TYPED_ZERO ;;
        typed-tail) flags='-DS_SLOT_TYPED_SCALAR -DS_SLOT_TYPED_TAIL' ;;
        pointer-result-negative) flags=-DS_SLOT_POINTER_RESULT_NEGATIVE ;;
        pointer-return) flags='-DS_SLOT_POINTER_RETURN -DS_SLOT_POINTER_RETURN_SAME_MAP' ;;
        pointer-return-stack) flags='-DS_SLOT_POINTER_RETURN -DS_SLOT_POINTER_RETURN_STACK' ;;
        pointer-return-forged) flags='-DS_SLOT_POINTER_RETURN -DS_SLOT_POINTER_RETURN_FORGED' ;;
        pointer-return-wrong) flags='-DS_SLOT_POINTER_RETURN -DS_SLOT_POINTER_RETURN_WRONG_TYPE' ;;
        pointer-return-stale) flags='-DS_SLOT_POINTER_RETURN -DS_SLOT_POINTER_RETURN_STALE' ;;
        export) flags=-DS_SLOT_TYPED_EXPORT ;;
        export-hold) flags='-DS_SLOT_TYPED_EXPORT -DS_SLOT_HOLD_BODY' ;;
        export-next) flags='-DS_SLOT_TYPED_EXPORT -DS_SLOT_REPLACEMENT' ;;
        export-fault) flags='-DS_SLOT_TYPED_EXPORT -DS_SLOT_EXPORT_FAULT' ;;
        context-hold) flags='-DS_SLOT_TYPED_SCALAR -DS_SLOT_HOLD_BODY' ;;
        context-next) flags='-DS_SLOT_TYPED_SCALAR -DS_SLOT_REPLACEMENT' ;;
        context-fault) flags='-DS_SLOT_TYPED_SCALAR -DS_SLOT_EXPORT_FAULT' ;;
        owned-return) flags=-DS_SLOT_OWNED_RETURN ;;
        owned-omit) flags='-DS_SLOT_OWNED_RETURN -DS_SLOT_OWNED_OMIT' ;;
        owned-fault) flags='-DS_SLOT_OWNED_RETURN -DS_SLOT_OWNED_FAULT' ;;
        owned-recapture) flags='-DS_SLOT_OWNED_RETURN -DS_SLOT_OWNED_RECAPTURE' ;;
        owned-step) flags='-DS_SLOT_OWNED_RETURN -DS_SLOT_OWNED_STEP' ;;
        owned-hold) flags='-DS_SLOT_OWNED_RETURN -DS_SLOT_OWNED_HOLD' ;;
        owned-borrowed) flags='-DS_SLOT_OWNED_RETURN -DS_SLOT_OWNED_BORROWED' ;;
        owned-leak) flags='-DS_SLOT_OWNED_RETURN -DS_SLOT_OWNED_LEAK' ;;
        owned-wrong-map) flags='-DS_SLOT_OWNED_RETURN -DS_SLOT_OWNED_WRONG_MAP' ;;
        owned-wrong-map-fault) flags='-DS_SLOT_OWNED_RETURN -DS_SLOT_OWNED_WRONG_MAP -DS_SLOT_OWNED_FAULT' ;;
    esac
    clang -target bpf -mcpu=v3 -O2 -g $flags \
        -c "$root/experiments/s-composed-perf/slot-program.bpf.c" -o "$work/root/$mode.o"
    llvm-objdump -dr "$work/root/$mode.o" > "$result/$mode.disassembly.txt"
done
# Fixed continuation regression through the existing C++ loop pass. Code is
# emitted by LLVM; no Python generator or source/IR text rewriting is used.
planner=${S_SLOT_PLANNER_DIR:-$root}
clang++ -fPIC -shared "$planner/tools/componentizer/plan/loop_steps.cpp" \
    -o "$work/loops.so" $(llvm-config --cxxflags --ldflags --libs core passes analysis) \
    -Wl,-z,defs > "$result/steps-build.log" 2>&1
clang -target bpf -I/usr/include/x86_64-linux-gnu -O1 -g -emit-llvm -c \
    -DP_STEP_CHILD_BODY "$planner/experiments/p-planner/loop-steps/direct-slot.bpf.c" \
    -o "$work/steps.bc"
P_LOOP_ROOT=retry opt -load-pass-plugin="$work/loops.so" -passes=p-loop-steps,verify \
    "$work/steps.bc" -o "$work/steps-stepped.bc" >> "$result/steps-build.log" 2>&1
opt -passes=always-inline,internalize,globaldce,verify \
    -internalize-public-api-list=step_entry,step_license,counts \
    "$work/steps-stepped.bc" -o "$work/steps-final.bc"
llc -mtriple=bpf -mcpu=v3 -filetype=obj "$work/steps-final.bc" -o "$work/root/steps.o"
llvm-objdump -dr "$work/root/steps.o" > "$result/steps.disassembly.txt"
# Exercise I's actual LLVM-emitted entry through the native L1 marshaller.
# Extract the untouched native definition from the fixture's Kbuild bitcode;
# all code production and ABI adaptation below are existing C++ passes.
compiler=${S_SLOT_COMPILER_DIR:-$work/compiler}
compiler_root=$work/compiler-snapshot
mkdir -p "$compiler_root/tools/componentizer/function_route" "$compiler_root/tools/componentizer/plan" \
    "$compiler_root/kernel/tools"
cp "$root/tools/componentizer/function_route"/*.cpp "$root/tools/componentizer/function_route"/*.h \
    "$root/tools/componentizer/function_route/build-compiler.sh" \
    "$compiler_root/tools/componentizer/function_route/"
cp "$root/tools/componentizer/plan"/*.h "$root/tools/componentizer/plan/x86_ir_pass.cpp" \
    "$compiler_root/tools/componentizer/plan/"
ln -snf "$root/kernel/tools/lib" "$compiler_root/kernel/tools/lib"
"$compiler_root/tools/componentizer/function_route/build-compiler.sh" "$compiler" \
    "$root/.build/libbpf-syscall-probe/build" \
    > "$result/compiler-entry-build.log" 2>&1
llvm-extract --recursive --func=s_slot_native_body "$work/slot-bench.o" -o "$work/compiler-source.bc"
printf '%s\n' s_slot_native_body > "$work/compiler-cohort.txt"
export EBPFOS_ROUTE_BTF="$output/vmlinux"
export EBPFOS_ROUTE_COHORT="$work/compiler-cohort.txt"
export EBPFOS_ROUTE_NATIVE_DECLARATIONS="$work/compiler-native.c"
opt -load-pass-plugin="$compiler/route_native_abi.so" -passes=ebpfos-route-native-abi \
    -disable-output "$work/compiler-source.bc" > "$result/compiler-native.json"
clang -O2 -g -mno-sse -mno-sse2 -mno-mmx -mno-red-zone -fno-pic -fno-pie \
    -mcmodel=kernel -ffreestanding -fno-builtin -emit-llvm -c \
    "$work/compiler-native.c" -o "$work/compiler-native.bc" \
    >> "$result/compiler-entry-build.log" 2>&1
export EBPFOS_ROUTE_NATIVE_ABI="$work/compiler-native.bc"
export EBPFOS_ROUTE_SYMBOL=s_slot_native_body
unset EBPFOS_ROUTE_COHORT
opt -load-pass-plugin="$compiler/route_entry.so" -passes=ebpfos-route-entry,verify \
    "$work/compiler-source.bc" -o "$work/compiler-entry.bc" > "$result/compiler-entry.json"
opt -load-pass-plugin="$compiler/route_slot.so" -passes=ebpfos-route-slot-program,verify \
    "$work/compiler-entry.bc" -o "$work/compiler-slot.bc" > "$result/compiler-slot.json"
clang++ -fPIC -shared "$compiler_root/tools/componentizer/plan/x86_ir_pass.cpp" \
    -o "$work/compiler-lifter.so" $(llvm-config --cxxflags --ldflags --libs core passes mc mcparser) \
    -Wl,-z,defs >> "$result/compiler-entry-build.log" 2>&1
P_X86_TABLE=${S_SLOT_X86_TABLE:-/workspaces/canonical/20261004-f696333e3/p-source-table.tsv} \
opt -load-pass-plugin="$work/compiler-lifter.so" -passes=p-x86-lower,verify \
    "$work/compiler-slot.bc" -o "$work/compiler-slot-lifted.bc" \
    >> "$result/compiler-entry-build.log" 2>&1
opt -passes=always-inline,internalize,globaldce,verify \
    -internalize-public-api-list=ebpfos_function_entry,ebpfos_slot_license \
    "$work/compiler-slot-lifted.bc" -o "$work/compiler-slot-final.bc"
opt -load-pass-plugin="$compiler/route_slot.so" -passes=ebpfos-route-validate-slot,verify \
    -disable-output "$work/compiler-slot-final.bc" > "$result/compiler-slot-validation.json"
llc -mtriple=bpf -mcpu=v3 -filetype=obj "$work/compiler-slot-final.bc" -o "$work/root/cpp-provider.o" \
    >> "$result/compiler-entry-build.log" 2>&1
llvm-objdump -dr "$work/root/cpp-provider.o" > "$result/cpp-provider.disassembly.txt"
sha256sum "$compiler"/*.so "$work/compiler-lifter.so" "$compiler_root/tools/componentizer/function_route"/*.cpp \
    "$compiler_root/tools/componentizer/function_route"/*.h "$compiler_root/tools/componentizer/plan"/* \
    > "$result/compiler-entry.sha256"
libbpf=${COMPOSED_LIBBPF_STATIC:-$root/.build/libbpf-syscall-probe/build/libbpf.a}
test -f "$libbpf"
gcc -O2 -Wall -Wextra -Werror -pthread -D__EXPORTED_HEADERS__ \
    -I "$root/kernel/tools/lib" -I "$root/kernel/include/uapi" \
    "$root/experiments/s-composed-perf/slot-run.c" -o "$work/root/slot-run" \
    "$libbpf" -lelf -lz -lzstd > "$result/driver-build.log" 2>&1
cp /bin/busybox "$work/root/bin/busybox"
# The census is the pinned 1,031-function diagnostic, not the mutable current
# BusyBox cohort. M2 repinning that table must not mix its denominator with
# this variant's canonical BTF and fixed assertion.
cohort=${S_SLOT_COHORT_FILE:-$root/experiments/m2-busybox-set/cohorts/1031-f696333e3/canonical-executed.tsv}
cp "$cohort" "$work/root/cohort.tsv"
cp /workspaces/canonical/20261004-f696333e3/vmlinux.btf "$work/root/canonical.btf"
sha256sum "$work/root/cohort.tsv" "$work/root/canonical.btf" > "$result/census-inputs.sha256"
ldd "$work/root/slot-run" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
    mkdir -p "$work/root$(dirname "$lib")"
    cp -L "$lib" "$work/root$lib"
done
cat > "$work/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
# Timing uses the kernel's selected clock without disabling its watchdog.
attempt=0
while [ "$attempt" -lt 150 ]; do
    source=$(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource)
    case "$source" in
        tsc|hpet|acpi_pm) break ;;
    esac
    /bin/busybox usleep 100000
    attempt=$((attempt + 1))
done
echo "S_SLOT_CLOCK $(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
/slot-run
status=$?
echo "S_SLOT_CLOCK_END $(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
echo "S_SLOT_GUEST_EXIT status=$status"
# Let the serial transport drain before reboot; a fast diagnostic failure
# otherwise truncates its final failure/status lines on the host.
/bin/busybox sleep 2
/bin/busybox reboot -f
INIT
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) \
    | gzip -1 > "$work/initramfs.gz"
set +e
timeout 150 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G \
    -kernel "$work/bzImage" -initrd "$work/initramfs.gz" \
    -append "console=ttyS0 panic=-1 kunit.enable=0 ${S_KERNEL_APPEND:-}" \
    -nographic -no-reboot > "$result/console.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" > "$result/qemu-exit.txt"
test "$status" -eq 0
rg -q '^S_SLOT_GUEST_EXIT status=0' "$result/console.log"
rg -q '^S_SLOT_PASS' "$result/console.log"
if [ "${S_SLOT_TIMING:-1}" = 0 ]; then
    printf '%s\n' 'Timing deferred; correctness checks completed.' > "$result/summary.txt"
else
    python3 "$root/experiments/s-composed-perf/summarize-slot.py" "$result/console.log" \
        > "$result/summary.txt"
fi
cat "$result/summary.txt"
