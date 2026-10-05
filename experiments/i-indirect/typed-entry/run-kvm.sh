#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
source=$(realpath "${1:?owned kernel snapshot required}")
output=$(realpath "${2:?reused kernel build directory required}")
provider=$(realpath "${3:?compiler-produced provider object required}")
contract=$(realpath "${4:?C++ slot contract JSON required}")
result=${5:?raw result directory required}
mkdir -p "$result"
result=$(realpath "$result")
work=$root/.build/i-indirect/typed-guest
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/proc" "$work/root/sys" "$work/root/tmp"
# Read compiler-produced names, not source or IR text. The diagnostic fixture
# calls one canonical function using its actual native prototype.
python3 - "$contract" "$work/flags" "$work/invocation" <<'PY'
import json,sys
row=json.load(open(sys.argv[1]))['__accumulate_pelt_segments']
names={'I_TYPED_PROBE':'native_call','I_TYPED_ORACLE':'native_oracle',
       'I_TYPED_BINDING':'slot','I_TYPED_COMPILED':'compiled','I_TYPED_FALLBACK':'fallback'}
open(sys.argv[2],'w').write(' '.join('-D'+key+'='+row[value] for key,value in names.items()))
open(sys.argv[3],'w').write(str(row['role'])+' '+str(96))
PY
cmp -s "$root/experiments/i-indirect/typed-entry/fixture.c" "$work/fixture.c" ||
    cp "$root/experiments/i-indirect/typed-entry/fixture.c" "$work/fixture.c"
printf '%s\n' 'obj-y := fixture.o' \
    "ccflags-y := -I$root/experiments/i-indirect/typed-entry $(cat "$work/flags")" > "$work/Makefile.tmp"
cmp -s "$work/Makefile.tmp" "$work/Makefile" || cp "$work/Makefile.tmp" "$work/Makefile"
make -C "$source" O="$output" LLVM=1 M="$work" fixture.o > "$result/fixture-build.log" 2>&1
# Instrumentation was emitted by the LLVM pass during the normal native build.
# Keep the same flags at relink so Kbuild reuses that build, not an uninstrumented
# variant. No kernel source body is patched by this experiment.
export EBPFOS_ROUTE_EMIT=1 EBPFOS_ROUTE_TYPED_NATIVE=1 EBPFOS_ROUTE_TYPED_ORACLE=1
export EBPFOS_ROUTE_COHORT="$root/.build/i-indirect/typed-entry-kernel-cohort.txt"
printf '%s\n' __accumulate_pelt_segments > "$EBPFOS_ROUTE_COHORT"
export EBPFOS_ROUTE_BTF=/workspaces/canonical/20261004-f696333e3/vmlinux
export EBPFOS_ROUTE_RUNTIME_BTF="$root/.build/i-indirect/typed-runtime.vmlinux"
export EBPFOS_ROUTE_NATIVE_ABI="$root/.build/i-indirect/native-abi.bc"
make -C "$source" O="$output" LLVM=1 -j4 \
    KCFLAGS="-fpass-plugin=$root/.build/i-indirect/typed-live/route_entry.so -fpass-plugin=$root/.build/i-indirect/typed-live/route_binding.so" \
    KBUILD_VMLINUX_OBJS="built-in.a lib/lib.a arch/x86/lib/lib.a $work/fixture.o" \
    bzImage > "$result/fixture-image-build.log" 2>&1
cp "$output/arch/x86/boot/bzImage" "$work/bzImage"
cp "$output/.config" "$result/kernel.config"
cp "$provider" "$work/root/provider.o"
if [ "$contract" != "$result/native-contract.json" ]; then
    cp "$contract" "$result/native-contract.json"
fi
cp "$work/root/provider.o" "$result/provider.o"
clang -target bpf -mcpu=v3 -O2 -g -c \
    "$root/experiments/i-indirect/typed-entry/fault.bpf.c" -o "$work/root/fault.o"
cp "$work/root/fault.o" "$result/fault.o"
sha256sum "$work/bzImage" "$result/provider.o" "$output/vmlinux" > "$result/identities.sha256"
clang --version > "$result/compiler.txt"
llvm-objdump -dr "$provider" > "$result/provider.disassembly.txt"
llvm-nm "$output/vmlinux" > "$result/kernel-symbols.txt"
gcc -O2 -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
    -I "$root/kernel/tools/lib" -I "$root/kernel/include/uapi" \
    "$root/experiments/i-indirect/typed-entry/run.c" -o "$work/root/typed-run" \
    "$root/.build/libbpf-syscall-probe/build/libbpf.a" -lelf -lz -lzstd > "$result/driver-build.log" 2>&1
cp /bin/busybox "$work/root/bin/busybox"
ln -sf busybox "$work/root/bin/sh"
ldd "$work/root/typed-run" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
    mkdir -p "$work/root$(dirname "$lib")"
    cp -L "$lib" "$work/root$lib"
done
cat > "$work/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
echo "I_TYPED_KERNEL $(/bin/busybox uname -a)"
/typed-run /provider.o $(/bin/busybox cat /invocation) /fault.o
status=$?
echo "I_TYPED_GUEST_EXIT status=$status"
/bin/busybox reboot -f
INIT
cp "$work/invocation" "$work/root/invocation"
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) | gzip -1 > "$work/initramfs.gz"
set +e
timeout 150 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G \
    -kernel "$work/bzImage" -initrd "$work/initramfs.gz" \
    -append 'console=ttyS0 panic=-1 kunit.enable=0 nokaslr' \
    -nographic -no-reboot > "$result/console.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" > "$result/qemu-exit.txt"
test "$status" -eq 0
rg -q '^I_TYPED_GUEST_EXIT status=0' "$result/console.log"
rg -q '^I_TYPED_PASS ' "$result/console.log"
rg '^I_TYPED_(KERNEL|ADMITTED|BUSYBOX|PASS|GUEST_EXIT)' "$result/console.log"
