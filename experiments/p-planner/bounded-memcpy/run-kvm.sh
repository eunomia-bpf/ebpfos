#!/bin/sh
# SPDX-License-Identifier: MIT
# Execute the lowered source-derived mpi_read_buffer with non-null inputs.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
method_ir=$(realpath "${1:?lowered source method IR required}")
kernel_image=$(realpath "${2:?KVM kernel image required}")
result=$(realpath -m "${3:?result directory required}")
mkdir -p "$result/root/bin" "$result/root/dev" "$result/root/opt/mpi" "$result/loader"

for file in ebpfos-elf.c ebpfos-elf.h ebpfos-sha256.c ebpfos-sha256.h; do
	cp "$root/cmd/$file" "$result/loader/$file"
done
clang-18 -target bpf -O2 -g -fshort-wchar -fno-delete-null-pointer-checks \
	-S -emit-llvm "$root/experiments/p-planner/bounded-memcpy/mpi_probe.bpf.c" \
	-o "$result/wrapper.ll"
llvm-extract-18 --func=mpi_read_buffer -S "$method_ir" -o "$result/method.ll"
llvm-link-18 -S "$result/wrapper.ll" "$result/method.ll" -o "$result/linked.ll"
# Test-only specialization: make the source method visible to the stock
# optimizer so it can propagate the wrapper's one-limb stack bound.
python3 - "$result/linked.ll" "$result/inline.ll" <<'PY'
from pathlib import Path
import re
import sys

source = Path(sys.argv[1]).read_text()
definition = re.search(r'^define[^\n]*@mpi_read_buffer\([^\n]*\) #[0-9]+', source, re.M)
if not definition:
    raise SystemExit('missing source method definition')
group = re.search(r'#([0-9]+)$', definition.group()).group(1)
attribute = f'attributes #{group} = {{'
if source.count(attribute) != 1:
    raise SystemExit('missing unique source method attribute group')
Path(sys.argv[2]).write_text(source.replace(attribute, attribute + ' alwaysinline', 1))
PY
opt-18 -passes='always-inline,default<O2>,globaldce' -S \
	"$result/inline.ll" -o "$result/final.ll"
if grep -q 'call.*@mpi_read_buffer' "$result/final.ll"; then
	printf 'source method was not inlined\n' >&2
	exit 1
fi
if grep -q 'call.*@llvm.memcpy' "$result/final.ll"; then
	printf 'dynamic memcpy remains in BPF IR\n' >&2
	exit 1
fi
llc-18 -march=bpf -filetype=obj "$result/final.ll" \
	-o "$result/root/opt/mpi/read.bpf.o"
cc -std=gnu11 -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-I"$result/loader" -I"$root/kernel/include/uapi" \
	"$root/experiments/p-planner/bounded-memcpy/mpi_runner.c" \
	"$result/loader/ebpfos-elf.c" "$result/loader/ebpfos-sha256.c" \
	-o "$result/root/bin/runner"
cc -O2 -static -Wall -Wextra -Werror \
	"$root/tests/component-call-execution/guest-debug-exit.c" \
	-o "$result/root/bin/guest-debug-exit"
cp /bin/busybox "$result/root/bin/busybox"
cat > "$result/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/runner
status=$?
sync
/bin/guest-debug-exit "$status"
/bin/busybox poweroff -f
INIT
chmod +x "$result/root/init"
(cd "$result/root" && find . -print0 | cpio --null -o --format=newc --quiet) \
	| gzip -9 > "$result/initramfs.gz"
sha256sum "$kernel_image" "$method_ir" "$result/final.ll" \
	"$result/root/opt/mpi/read.bpf.o" > "$result/identity.txt"
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$kernel_image" -initrd "$result/initramfs.gz" \
	-append 'console=ttyS0 loglevel=0 panic=-1 kunit.enable=0' \
	-nographic -no-reboot > "$result/console.log" 2>&1
status=$?
set -e
grep 'MPI_COPY' "$result/console.log" > "$result/summary.txt" || true
printf 'qemu_status=%s\n' "$status" >> "$result/summary.txt"
cat "$result/summary.txt"
test "$status" -eq 1
grep -q 'MPI_COPY_EXEC_PASS cases=12' "$result/console.log"
