#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
PACKAGE_A=${1:?source component package A required}
PACKAGE_B=${2:?source component package B required}
KERNEL_OUT=${3:?target kernel output required}
OUTPUT=${4:?runtime image output required}
RUNNER=${5:?runtime runner output required}
NUCLEUS_DIR="$KERNEL_OUT/kernel/ebpfos"
LINEAGE="$KERNEL_OUT/ebpfos-target-config-lineage.json"
HARDWARE_TABLE="$ROOT/contracts/platform/x86_64-kvm-virtio.hardware-roots.json"
KOPERATION_SPEC="$ROOT/kernel/kernel/ebpfos/koperation-operations.json"
BPFTOOL=${BPFTOOL:-"$ROOT/kernel/tools/bpf/bpftool/bpftool"}
SYSCALL_TABLE="$ROOT/contracts/platform/x86_64-kvm-virtio.syscall-root.json"
IRQ_TABLE="$ROOT/contracts/platform/x86_64-kvm-virtio.irq-root.json"
PROCESS_TABLE="$ROOT/contracts/platform/x86_64-kvm-virtio.process-root.json"
DEVICE_TABLE="$ROOT/contracts/platform/x86_64-kvm-virtio.device-root.json"
KOPERATION_KFUNC=bpf_ebpfos_kprog_machine_register
HEADER_STAGE=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-runtime-uapi.XXXXXX")
trap 'rm -rf -- "$HEADER_STAGE"' EXIT HUP INT TERM

case "$OUTPUT" in "$ROOT/.build/"*) ;; *)
	echo "output must be under .build" >&2
	exit 2
	;;
esac
for object in koperation-generated.o koperation.o runtime_root.o runtime_syscall_64.o; do
	test -s "$NUCLEUS_DIR/$object"
done
test -s "$LINEAGE"
test -s "$HARDWARE_TABLE"
test -s "$KOPERATION_SPEC"
test -x "$BPFTOOL"
test -s "$SYSCALL_TABLE"
test -s "$IRQ_TABLE"
test -s "$PROCESS_TABLE"
test -s "$DEVICE_TABLE"
python3 "$ROOT/tools/component-gen/hardware_root_gen.py" \
	--table "$HARDWARE_TABLE" --koperation-spec "$KOPERATION_SPEC" \
	--output "$HEADER_STAGE/hardware-root.s"
llvm-mc-18 -triple=bpfel -filetype=obj "$HEADER_STAGE/hardware-root.s" \
	-o "$HEADER_STAGE/hardware-root.bpf.o"
python3 "$ROOT/tools/component-gen/syscall_root_gen.py" \
	--table "$SYSCALL_TABLE" --profile forward-v1 \
	--output "$HEADER_STAGE/syscall-root-a.s"
python3 "$ROOT/tools/component-gen/syscall_root_gen.py" \
	--table "$SYSCALL_TABLE" --profile reverse-v1 \
	--output "$HEADER_STAGE/syscall-root-b.s"
llvm-mc-18 -triple=bpfel -filetype=obj "$HEADER_STAGE/syscall-root-a.s" \
	-o "$HEADER_STAGE/syscall-root-a.bpf.o"
llvm-mc-18 -triple=bpfel -filetype=obj "$HEADER_STAGE/syscall-root-b.s" \
	-o "$HEADER_STAGE/syscall-root-b.bpf.o"
python3 "$ROOT/tools/component-gen/irq_root_gen.py" \
	--table "$IRQ_TABLE" --koperation-spec "$KOPERATION_SPEC" \
	--profile forward-v1 \
	--output "$HEADER_STAGE/irq-root-a.s"
python3 "$ROOT/tools/component-gen/irq_root_gen.py" \
	--table "$IRQ_TABLE" --koperation-spec "$KOPERATION_SPEC" \
	--profile reverse-v1 \
	--output "$HEADER_STAGE/irq-root-b.s"
llvm-mc-18 -triple=bpfel -filetype=obj "$HEADER_STAGE/irq-root-a.s" \
	-o "$HEADER_STAGE/irq-root-a.bpf.o"
llvm-mc-18 -triple=bpfel -filetype=obj "$HEADER_STAGE/irq-root-b.s" \
	-o "$HEADER_STAGE/irq-root-b.bpf.o"
python3 "$ROOT/tools/component-gen/process_root_gen.py" \
	--table "$PROCESS_TABLE" --profile forward-v1 \
	--output "$HEADER_STAGE/process-root-a.s"
python3 "$ROOT/tools/component-gen/process_root_gen.py" \
	--table "$PROCESS_TABLE" --profile reverse-v1 \
	--output "$HEADER_STAGE/process-root-b.s"
llvm-mc-18 -triple=bpfel -filetype=obj "$HEADER_STAGE/process-root-a.s" \
	-o "$HEADER_STAGE/process-root-a.bpf.o"
llvm-mc-18 -triple=bpfel -filetype=obj "$HEADER_STAGE/process-root-b.s" \
	-o "$HEADER_STAGE/process-root-b.bpf.o"
python3 "$ROOT/tools/component-gen/device_root_gen.py" \
	--table "$DEVICE_TABLE" --koperation-spec "$KOPERATION_SPEC" \
	--profile forward-v1 \
	--output "$HEADER_STAGE/device-root-a.s"
python3 "$ROOT/tools/component-gen/device_root_gen.py" \
	--table "$DEVICE_TABLE" --koperation-spec "$KOPERATION_SPEC" \
	--profile reverse-v1 \
	--output "$HEADER_STAGE/device-root-b.s"
llvm-mc-18 -triple=bpfel -filetype=obj "$HEADER_STAGE/device-root-a.s" \
	-o "$HEADER_STAGE/device-root-a.bpf.o"
llvm-mc-18 -triple=bpfel -filetype=obj "$HEADER_STAGE/device-root-b.s" \
	-o "$HEADER_STAGE/device-root-b.bpf.o"
kfunc_btf_id=$("$BPFTOOL" btf dump file "$KERNEL_OUT/vmlinux" \
	format raw | awk -v name="$KOPERATION_KFUNC" \
	'$2 == "FUNC" && $3 == "\047" name "\047" { value=$1; gsub(/[][]/, "", value); print value }')
lstar_address=$(nm -n "$KERNEL_OUT/vmlinux" | awk \
	'$3 == "entry_SYSCALL_64" { print "0x" $1 }')
irq_entry_descriptor=$(awk \
	'$1 == "#define" && $2 == "EBPFOS_RUNTIME_IRQ_ENTRY_DESCRIPTOR_SHA256_HEX" { value=$3; gsub(/"/, "", value); print value }' \
	"$NUCLEUS_DIR/koperation-generated.h")
test -n "$kfunc_btf_id"
test "$(printf '%s\n' "$kfunc_btf_id" | wc -l)" -eq 1
test -n "$lstar_address"
test "$(printf '%s\n' "$lstar_address" | wc -l)" -eq 1
test -n "$irq_entry_descriptor"
test "${#irq_entry_descriptor}" -eq 64
test ! -L "$OUTPUT"
if [ -e "$OUTPUT" ]; then
	find "$OUTPUT" -depth -mindepth 1 -delete
	rmdir "$OUTPUT"
fi
mkdir -p "$(dirname -- "$OUTPUT")" "$(dirname -- "$RUNNER")"
PYTHONPATH="$ROOT/tools/component-gen" python3 \
	"$ROOT/tools/component-gen/target_runtime_image.py" \
	--package-a "$PACKAGE_A" --package-b "$PACKAGE_B" \
	--nucleus-object "$NUCLEUS_DIR/koperation-generated.o" \
	--nucleus-object "$NUCLEUS_DIR/koperation.o" \
	--nucleus-object "$NUCLEUS_DIR/runtime_root.o" \
	--nucleus-object "$NUCLEUS_DIR/runtime_syscall_64.o" \
	--config-lineage "$LINEAGE" \
	--hardware-root-object "$HEADER_STAGE/hardware-root.bpf.o" \
	--hardware-root-table "$HARDWARE_TABLE" \
	--koperation-spec "$KOPERATION_SPEC" \
	--hardware-kfunc-btf-id "$kfunc_btf_id" \
	--syscall-object-a "$HEADER_STAGE/syscall-root-a.bpf.o" \
	--syscall-object-b "$HEADER_STAGE/syscall-root-b.bpf.o" \
	--syscall-table "$SYSCALL_TABLE" \
	--irq-object-a "$HEADER_STAGE/irq-root-a.bpf.o" \
	--irq-object-b "$HEADER_STAGE/irq-root-b.bpf.o" \
	--irq-table "$IRQ_TABLE" \
	--irq-entry-descriptor-sha256 "$irq_entry_descriptor" \
	--process-object-a "$HEADER_STAGE/process-root-a.bpf.o" \
	--process-object-b "$HEADER_STAGE/process-root-b.bpf.o" \
	--process-table "$PROCESS_TABLE" \
	--device-object-a "$HEADER_STAGE/device-root-a.bpf.o" \
	--device-object-b "$HEADER_STAGE/device-root-b.bpf.o" \
	--device-table "$DEVICE_TABLE" \
	--donor-lstar-address "$lstar_address" --output "$OUTPUT"
mkdir -p "$HEADER_STAGE/linux"
cp "$ROOT/kernel/include/uapi/linux/ebpfos_runtime.h" "$HEADER_STAGE/linux/"
cc -O2 -static -Wall -Wextra -Werror \
	-I"$ROOT/cmd" -I"$HEADER_STAGE" \
	-I"$PACKAGE_A" -I"$OUTPUT" \
	"$ROOT/cmd/ebpfos-target-root-test.c" \
	"$ROOT/cmd/ebpfos-elf.c" "$ROOT/cmd/ebpfos-sha256.c" \
	-o "$RUNNER" -pthread
printf '%s\n' \
	"EBPFOS_TARGET_RUNTIME_RUNNER_PASS sha256=$(sha256sum "$RUNNER" | awk '{print $1}')"
