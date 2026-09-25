#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
KERNEL_OUT=${1:?donor kernel output required}
INITRAMFS=${2:?donor initramfs required}
RESULT_DIR=${3:?result directory required}
RUNTIME=${4:?successor runtime directory required}
CONTRACT=${5:?successor donor contract directory required}
BZIMAGE="$KERNEL_OUT/arch/x86/boot/bzImage"
LINEAGE="$KERNEL_OUT/ebpfos-target-config-lineage.json"
RUNTIME_MANIFEST="$RUNTIME/runtime-image.manifest.json"
SOURCE_ROOT=${SELFHOST_SOURCE_ROOT:-"$ROOT"}
KVM_DEVICE=${SELFHOST_KVM_DEVICE:-/dev/kvm}

EXIT_STAGE=$(mktemp -d /tmp/ebpfos-stage-exit.XXXXXX)
trap 'rm -rf -- "$EXIT_STAGE"' EXIT HUP INT TERM

require_precondition()
{
	description=$1
	shift
	if "$@"; then
		return 0
	else
		status=$?
	fi
	printf 'selfhost-successor-stage: precondition failed (status=%d): %s\n' \
		"$status" "$description" >&2
	return "$status"
}

require_precondition "KVM device is a character device: $KVM_DEVICE" \
	test -c "$KVM_DEVICE"
require_precondition "donor kernel image is non-empty: $BZIMAGE" \
	test -s "$BZIMAGE"
require_precondition "donor initramfs is non-empty: $INITRAMFS" \
	test -s "$INITRAMFS"
require_precondition "successor runtime image is non-empty: $RUNTIME/successor-runtime.bin" \
	test -s "$RUNTIME/successor-runtime.bin"
require_precondition "successor runtime manifest is non-empty: $RUNTIME_MANIFEST" \
	test -s "$RUNTIME_MANIFEST"
require_precondition "publication transaction is non-empty: $CONTRACT/root-publication-transaction.bin" \
	test -s "$CONTRACT/root-publication-transaction.bin"
require_precondition "donor contract manifest is non-empty: $CONTRACT/donor-contract.manifest.json" \
	test -s "$CONTRACT/donor-contract.manifest.json"
require_precondition "kernel config lineage is non-empty: $LINEAGE" \
	test -s "$LINEAGE"
require_precondition "donor kernel config is readable: $KERNEL_OUT/.config" \
	test -s "$KERNEL_OUT/.config"
# The stage guest returns through the isa-debug-exit port, and userspace may
# only claim that port when the booted kernel grants I/O-port privilege and
# exposes the port device.  A kernel without them can only report the absent
# channel after a full boot, so refuse the run here instead.
require_precondition "donor kernel grants the guest exit channel (CONFIG_X86_IOPL_IOPERM=y)" \
	grep -qx 'CONFIG_X86_IOPL_IOPERM=y' "$KERNEL_OUT/.config"
require_precondition "donor kernel exposes the guest exit device (CONFIG_DEVPORT=y)" \
	grep -qx 'CONFIG_DEVPORT=y' "$KERNEL_OUT/.config"
publication_commit=${SELFHOST_SUCCESSOR_COMMIT:-0}
expect_workload=${SELFHOST_SUCCESSOR_EXPECT_WORKLOAD:-0}
case "$expect_workload" in
	0) workload_monitor_arg= ;;
	1) workload_monitor_arg=--expect-successor-workload ;;
	*) echo "invalid SELFHOST_SUCCESSOR_EXPECT_WORKLOAD" >&2; exit 2 ;;
esac
# A workload oracle is only observable after root publication commits: only the
# committed path runs the publication monitor, and only the monitor reads the
# successor task's own UART and termination state.  A declared workload in the
# returning physical-stage path would otherwise skip that monitor entirely and
# still emit the workload pass token, so refuse the combination before the run
# creates any result path.
if test "$expect_workload" = 1 && test "$publication_commit" != 1; then
	printf 'selfhost-successor-stage: a declared workload requires SELFHOST_SUCCESSOR_COMMIT=1\n' >&2
	exit 2
fi
mkdir -p "$EXIT_STAGE/root"
magic=$(od -An -tx1 -N2 "$INITRAMFS" | tr -d ' \n')
case "$magic" in
	1f8b)
		gzip -cd "$INITRAMFS" | (cd "$EXIT_STAGE/root" && cpio -id --quiet)
		;;
	3037)
		(cd "$EXIT_STAGE/root" && cpio -id --quiet) <"$INITRAMFS"
		;;
	*)
		printf 'selfhost-successor-stage: unsupported initramfs encoding for guest exit channel: %s\n' \
			"$magic" >&2
		exit 2
		;;
esac
require_precondition "donor init exists for guest exit integration" \
	test -f "$EXIT_STAGE/root/init"
mkdir -p "$EXIT_STAGE/root/bin"
cc -O2 -static -Wall -Wextra -Werror \
	"$SOURCE_ROOT/tests/component-call-execution/guest-debug-exit.c" \
	-o "$EXIT_STAGE/root/bin/ebpfos-guest-debug-exit"
# The donor init prints the workload oracle and the stage marker to the same
# UART the kernel uses for its asynchronous PS/2 probe output, which can land
# inside a marker line and read as a missing token.  Quiesce the kernel
# console first, then append the exit-channel endpoints.
python3 - "$EXIT_STAGE/root/init" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
text = path.read_text()
parts = text.split("exec /bin/busybox poweroff -f")
if len(parts) != 3:
    raise SystemExit("donor init must contain exactly two poweroff endpoints")
header, _, rest = parts[0].partition("\n")
if not rest:
    raise SystemExit("donor init must have a script body after its shebang")
path.write_text(
    header + "\n"
    + "/bin/busybox dmesg -n 1 2>/dev/null || true\n"
    + rest
    + "/bin/ebpfos-guest-debug-exit 1\n/bin/busybox poweroff -f"
    + parts[1]
    + "/bin/ebpfos-guest-debug-exit 0\n/bin/busybox poweroff -f"
    + parts[2]
)
PY
(cd "$EXIT_STAGE/root" && find . -print0 | LC_ALL=C sort -z | \
	cpio --null -o --format=newc --quiet --owner=0:0 --reproducible \
	>"$EXIT_STAGE/exit-integrated.cpio")
BOOT_INITRAMFS="$EXIT_STAGE/initramfs"
case "$magic" in
	1f8b)
		gzip -9 -n <"$EXIT_STAGE/exit-integrated.cpio" >"$BOOT_INITRAMFS"
		;;
	3037)
		cp "$EXIT_STAGE/exit-integrated.cpio" "$BOOT_INITRAMFS"
		;;
esac
if ! test -d "$SOURCE_ROOT/.git"; then
	require_precondition "source root is a Git repository: $SOURCE_ROOT" \
		git -C "$SOURCE_ROOT" rev-parse --git-dir >/dev/null
fi
require_precondition "result path does not already exist: $RESULT_DIR" \
	test ! -e "$RESULT_DIR"
parent_source_commit=$(git -C "$SOURCE_ROOT" rev-parse HEAD)
parent_source_tree=$(git -C "$SOURCE_ROOT" rev-parse 'HEAD^{tree}')
if test -n "$(git -C "$SOURCE_ROOT" status --porcelain --untracked-files=no)"; then
	parent_tracked_dirty=1
else
	parent_tracked_dirty=0
fi
if test "${SELFHOST_REQUIRE_CLEAN_SOURCE:-0}" = 1; then
	require_precondition "source tree has no tracked changes: $SOURCE_ROOT" \
		test "$parent_tracked_dirty" -eq 0
fi
kernel_source_commit=$(python3 -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8")).get("kernel_commit")
if not isinstance(value, str) or len(value) != 40:
    raise SystemExit("invalid kernel source commit in config lineage")
print(value)
' "$LINEAGE")
# A runtime built without the authenticated role program set carries no native
# code at all: every independently verified entrypoint is missing and its
# upstream-resolved kfuncs stay deferred.  Such a runtime is the successor
# interpreter alone, so recording its workload as the accepted chain would
# measure the wrong implementation.  The manifest's own placed-native record is
# the authority, and it is checked before the numeric closure probes so a
# runtime that is the wrong implementation is refused on identity, not on a
# count it happens to satisfy.
require_precondition "successor runtime carries independently verified upstream JIT native code" \
	python3 -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8")).get(
    "inputs", {}).get("upstream_jit_native")
if not isinstance(value, dict) or not value:
    raise SystemExit("successor runtime has no upstream JIT native code")
' "$RUNTIME_MANIFEST"
mapped_pages=$(python3 -c '
import json, sys
manifest = json.load(open(sys.argv[1], encoding="utf-8"))
value = manifest.get("counts", {}).get("mapped_pages")
if not isinstance(value, int) or value <= 0:
    raise SystemExit("invalid successor mapped_pages")
print(value)
' "$RUNTIME_MANIFEST")
percpu_instances=$(python3 -c '
import json, sys
manifest = json.load(open(sys.argv[1], encoding="utf-8"))
value = manifest.get("counts", {}).get("percpu_instances")
if value != 4 or not manifest.get("per_cpu_typed_arenas_instantiated"):
    raise SystemExit("invalid successor per-CPU instance closure")
print(value)
' "$RUNTIME_MANIFEST")
percpu_relocations=$(python3 -c '
import json, sys
manifest = json.load(open(sys.argv[1], encoding="utf-8"))
value = manifest.get("counts", {}).get("percpu_bpf_relocations")
if not isinstance(value, int) or value <= 0 or not manifest.get(
        "per_cpu_bpf_addressing_verifier_visible"):
    raise SystemExit("invalid successor per-CPU relocation closure")
print(value)
' "$RUNTIME_MANIFEST")
allocator_pages=$(python3 -c '
import json, sys
manifest = json.load(open(sys.argv[1], encoding="utf-8"))
value = manifest.get("counts", {}).get("allocator_pages")
if not isinstance(value, int) or value <= 0 or not manifest.get(
        "successor_free_page_arena_instantiated"):
    raise SystemExit("invalid successor free-page arena")
print(value)
' "$RUNTIME_MANIFEST")
descriptor_roots=$(python3 -c '
import json, sys
manifest = json.load(open(sys.argv[1], encoding="utf-8"))
value = manifest.get("counts", {}).get("cpu_descriptor_roots")
if value != 4 or not manifest.get("per_cpu_gdt_tss_roots_materialized") or not manifest.get(
        "per_cpu_descriptor_koperations_semantic_bound"):
    raise SystemExit("invalid successor CPU descriptor roots")
print(value)
' "$RUNTIME_MANIFEST")
boot_mm_roots=$(python3 -c '
import json, sys
manifest = json.load(open(sys.argv[1], encoding="utf-8"))
value = manifest.get("counts", {}).get("boot_mm_roots")
if value != 1 or manifest.get("counts", {}).get("boot_task_roots") != 1 or not manifest.get(
        "compiled_boot_task_mm_state_materialized") or not manifest.get(
        "compiled_boot_mm_bound_to_successor_cr3") or not manifest.get(
        "per_cpu_current_task_bound_to_successor_state"):
    raise SystemExit("invalid successor compiled boot task/MM root")
print(value)
' "$RUNTIME_MANIFEST")
handoff_bridge_roots=$(python3 -c '
import json, sys
manifest = json.load(open(sys.argv[1], encoding="utf-8"))
value = manifest.get("counts", {}).get("handoff_bridge_roots")
if value != 1 or manifest.get("counts", {}).get("handoff_alias_mappings") != 2 or not manifest.get(
        "successor_handoff_bridge_semantic_bound") or not manifest.get(
        "successor_handoff_alias_instantiated"):
    raise SystemExit("invalid successor generated handoff bridge")
print(value)
' "$RUNTIME_MANIFEST")
component_probe_fuel=$(python3 -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8")).get(
    "inputs", {}).get("component_probe_lineage", {}).get("fuel")
if not isinstance(value, int) or value < 2:
    raise SystemExit("invalid generated component probe fuel")
print(value)
' "$RUNTIME_MANIFEST")
component_probe_portal=$(python3 -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8")).get(
    "inputs", {}).get("component_probe_lineage", {}).get("portal_index")
if not isinstance(value, int) or value < 0:
    raise SystemExit("invalid generated component probe portal")
print(value)
' "$RUNTIME_MANIFEST")
component_probe_portal_abi=$(python3 -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8")).get(
    "inputs", {}).get("component_probe_lineage", {}).get("portal_abi")
if value != 1:
    raise SystemExit("generated component probe portal ABI is not executable")
print(value)
' "$RUNTIME_MANIFEST")
component_probe_descriptor=$(python3 -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8")).get(
    "inputs", {}).get("component_probe_lineage", {}).get("descriptor_identity")
if not isinstance(value, str) or not value.startswith("sha256:") or len(value) != 71:
    raise SystemExit("invalid generated component probe descriptor")
print(value)
' "$RUNTIME_MANIFEST")
component_probe_idle_portal=$(python3 -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8")).get(
    "inputs", {}).get("component_probe_lineage", {}).get("idle_portal_index")
if not isinstance(value, int) or value < 0:
    raise SystemExit("invalid generated component idle portal")
print(value)
' "$RUNTIME_MANIFEST")
component_probe_idle_portal_abi=$(python3 -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8")).get(
    "inputs", {}).get("component_probe_lineage", {}).get("idle_portal_abi")
# The state portal at component_probe_portal must be a dynamic gs load64
# (ABI 1) and is checked above.  The idle portal is a different portal: it
# reaches a verified KOperation leaf, whose descriptor is a direct template
# call, so portal_abi() reports direct (0).  Do not pin a literal here; the
# idle portal must simply carry a defined ABI, and the guest echo below
# already requires that value to match the manifest exactly.
if not isinstance(value, int) or isinstance(value, bool) or value < 0:
    raise SystemExit("generated component idle portal ABI is invalid")
print(value)
' "$RUNTIME_MANIFEST")
component_probe_idle_descriptor=$(python3 -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8")).get(
    "inputs", {}).get("component_probe_lineage", {}).get(
        "idle_descriptor_identity")
if not isinstance(value, str) or not value.startswith("sha256:") or len(value) != 71:
    raise SystemExit("invalid generated component idle descriptor")
print(value)
' "$RUNTIME_MANIFEST")
component_probe_store=$(python3 -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8")).get(
    "inputs", {}).get("component_probe_lineage", {}).get("store_address")
if not isinstance(value, int) or value <= 0:
    raise SystemExit("invalid generated component probe store address")
print(f"{value:016x}")
' "$RUNTIME_MANIFEST")
component_probe_store_resource=$(python3 -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8")).get(
    "inputs", {}).get("component_probe_lineage", {}).get(
        "store_resource_index")
if not isinstance(value, int) or value < 0:
    raise SystemExit("invalid generated component probe store resource")
print(value)
' "$RUNTIME_MANIFEST")
component_probe_store_identity=$(python3 -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8")).get(
    "inputs", {}).get("component_probe_lineage", {}).get(
        "store_resource_identity")
if not isinstance(value, str) or not value.startswith("sha256:") or len(value) != 71:
    raise SystemExit("invalid generated component probe store identity")
print(value)
' "$RUNTIME_MANIFEST")
component_probe_store_bytes=$(python3 -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8")).get(
    "inputs", {}).get("component_probe_lineage", {}).get("store_bytes")
if value not in (1, 2, 4, 8):
    raise SystemExit("invalid generated component probe store width")
print(value)
' "$RUNTIME_MANIFEST")
component_probe_entry_state=$(python3 -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8")).get(
    "inputs", {}).get("component_probe_lineage", {}).get("entry_state")
# The compiled AP bring-up path enters the canonical idle loop with a real
# cpuhp state.  Zero means the entry argument was left uninitialized, which
# would make cpuhp_online_idle take its early return and skip the idle
# portal entirely, so reject it here as well as in the generator.
if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
    raise SystemExit("generated component probe entry state is unbound")
print(value)
' "$RUNTIME_MANIFEST")
component_probe_data_loads=$(python3 -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8")).get(
    "inputs", {}).get("component_probe_lineage", {}).get("data_loads")
if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
    raise SystemExit("generated component probe data loads are absent")
print(value)
' "$RUNTIME_MANIFEST")
component_probe_data_stores=$(python3 -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8")).get(
    "inputs", {}).get("component_probe_lineage", {}).get("data_stores")
if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
    raise SystemExit("generated component probe data stores are absent")
print(value)
' "$RUNTIME_MANIFEST")
deferred_compiler_relocations=$(python3 -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8")).get(
    "counts", {}).get("upstream_compiler_relocations")
if not isinstance(value, int) or value < 0:
    raise SystemExit("invalid successor deferred compiler relocations")
print(value)
' "$RUNTIME_MANIFEST")
mkdir -p "$RESULT_DIR"
cp "$LINEAGE" "$RESULT_DIR/config-lineage.json"
cp "$RUNTIME_MANIFEST" "$RESULT_DIR/runtime-image.manifest.json"
cp "$CONTRACT/donor-contract.manifest.json" \
	"$RESULT_DIR/donor-contract.manifest.json"
cp "$CONTRACT/root-publication-transaction.bin" \
	"$RESULT_DIR/root-publication-transaction.bin"
for artifact in percpu-instances.ndjson machine-root-table.ndjson \
	verifier-jobs.ndjson runtime-entry-points.json allocator-state.json \
	cpu-descriptor-lineage.json process-layout-lineage.json \
	boot-task-mm-state.json component-probe-lineage.json \
	replacement-transaction-lineage.json; do
	test -s "$RUNTIME/$artifact"
	cp "$RUNTIME/$artifact" "$RESULT_DIR/$artifact"
done
python3 "$SOURCE_ROOT/tests/target-source-closure/run_target_successor_runtime.py" \
	"$RUNTIME" >"$RESULT_DIR/runtime-probe.log" 2>&1
grep -F "percpu_instances=4 percpu_lddw=$percpu_relocations " \
	"$RESULT_DIR/runtime-probe.log"
grep -F "cpu_descriptor_roots=$descriptor_roots gdt_tss_koperation_identity=PASS " \
	"$RESULT_DIR/runtime-probe.log"
grep -F "boot_task_mm_root=PASS current_task_cpus=4 " \
	"$RESULT_DIR/runtime-probe.log"
grep -F "allocator_pages=$allocator_pages allocator_ownership=PASS " \
	"$RESULT_DIR/runtime-probe.log"
grep -F "publication_state=EMPTY_SUCCESSOR_OWNED " \
	"$RESULT_DIR/runtime-probe.log"
grep -F "different_digest_replacement=GENERATED_CANONICAL_BPF " \
	"$RESULT_DIR/runtime-probe.log"
grep -F "handoff_bridge=GENERATED_RX_ALIAS root_publication=NOT_PERFORMED " \
	"$RESULT_DIR/runtime-probe.log"
grep -F "canonical_component_probe=GENERATED_REVERIFY_THEN_KOPERATION component_probe_fuel=$component_probe_fuel component_probe_portal=$component_probe_portal component_probe_portal_abi=$component_probe_portal_abi component_probe_idle_portal=$component_probe_idle_portal component_probe_idle_portal_abi=$component_probe_idle_portal_abi " \
	"$RESULT_DIR/runtime-probe.log"
grep -F "component_probe_store_bytes=$component_probe_store_bytes component_probe_entry_state=$component_probe_entry_state component_probe_data_loads=$component_probe_data_loads component_probe_data_stores=$component_probe_data_stores " \
	"$RESULT_DIR/runtime-probe.log"
grep -F "component_probe_store=$component_probe_store component_probe_store_resource=$component_probe_store_identity component_probe_store_bytes=$component_probe_store_bytes " \
	"$RESULT_DIR/runtime-probe.log"
grep -F "upstream_compiler_relocations_deferred=$deferred_compiler_relocations " \
	"$RESULT_DIR/runtime-probe.log"
successor_image_bytes=$(stat -c %s "$RUNTIME/successor-runtime.bin")
successor_reserve_mib=$(( (successor_image_bytes + 1048575) / 1048576 ))
successor_reserve="ebpfos_successor=${successor_reserve_mib}M@32M"
if test "$publication_commit" = 1; then
	# AF_UNIX paths are limited to 107 usable bytes on Linux.  Evidence paths
	# intentionally carry the milestone identity and can exceed that limit, so
	# keep only the transient QMP transport in a short private directory.
	qmp_dir=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-qmp.XXXXXX")
	qmp_socket="$qmp_dir/qmp.sock"
	qemu_debug_args=
	if test "${SELFHOST_QEMU_INTERRUPT_TRACE:-0}" = 1; then
		qemu_debug_args="-d int,cpu_reset,guest_errors -D $RESULT_DIR/qemu-interrupt.log -no-shutdown"
	fi
	set +e
	# qemu_debug_args is an intentional optional pair of development-only
	# arguments; RESULT_DIR is repository-generated and contains no whitespace.
	# shellcheck disable=SC2086
	qemu-system-x86_64 \
		-enable-kvm -cpu host -smp 4 -m 512M -nodefaults -display none \
		-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
		$qemu_debug_args \
		-serial "file:$RESULT_DIR/stdout.log" -monitor none \
		-qmp "unix:$qmp_socket,server=on,wait=off" \
		-kernel "$BZIMAGE" -initrd "$BOOT_INITRAMFS" \
		-append "console=ttyS0 earlyprintk=serial panic=-1 $successor_reserve ebpfos_successor_commit=1" \
		-no-reboot >"$RESULT_DIR/qemu.stdout.log" \
		2>"$RESULT_DIR/stderr.log" &
	qemu_pid=$!
	python3 "$SOURCE_ROOT/scripts/run-selfhost-successor-publication-monitor.py" \
		--qmp "$qmp_socket" --serial "$RESULT_DIR/stdout.log" \
		--entry-points "$RUNTIME/runtime-entry-points.json" \
		--application-oracle-address \
		"${SELFHOST_APPLICATION_ORACLE_ADDRESS:-0}" \
		--workload-timeout "${SELFHOST_SUCCESSOR_WORKLOAD_TIMEOUT:-120}" \
		$workload_monitor_arg \
		--output "$RESULT_DIR" >"$RESULT_DIR/publication-monitor.log" 2>&1
	monitor_status=$?
	printf '%s\n' "$monitor_status" >"$RESULT_DIR/publication-monitor.exit"
	if test "$monitor_status" -ne 0; then
		kill "$qemu_pid" 2>/dev/null || true
	fi
	wait "$qemu_pid"
	status=$?
	rm -f "$qmp_socket"
	rmdir "$qmp_dir"
	set -e
else
	set +e
	timeout 120 qemu-system-x86_64 \
		-enable-kvm -cpu host -smp 4 -m 512M -nodefaults -display none \
		-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
		-serial stdio -monitor none -kernel "$BZIMAGE" -initrd "$BOOT_INITRAMFS" \
		-append "console=ttyS0 earlyprintk=serial panic=-1 $successor_reserve" \
		-no-reboot >"$RESULT_DIR/stdout.log" 2>"$RESULT_DIR/stderr.log"
	status=$?
	set -e
fi
printf '%s\n' "$status" >"$RESULT_DIR/qemu.exit"
if test "$publication_commit" = 1; then
	# A committed successor is non-returning: publication hands every CPU to
	# the successor, the donor init never regains control, and the monitor
	# stops QEMU over QMP after it has read the raw guest workload token and
	# the successor task's own termination state.  QEMU's own status is that
	# `quit` (zero), not a guest exit, so the isa-debug-exit decode below
	# applies only to the returning physical-stage path.  What the committed
	# path requires instead is the monitor's pass, which already demands both
	# the exact UART oracle and the observed successor exit status.
	test "$monitor_status" -eq 0
	guest_status=MONITOR_OBSERVED
else
	if test $((status & 1)) -ne 1; then
		printf 'selfhost-successor-stage: guest exit channel absent (qemu status %s)\n' \
			"$status" >&2
		exit 1
	fi
	guest_status=$(((status - 1) / 2))
	test "$guest_status" -eq 0
fi
grep -F 'EBPFOS_SELFHOST_SUCCESSOR_STAGE_ORACLE_PASS' \
	"$RESULT_DIR/stdout.log"
grep -F "mapped_pages=$mapped_pages idt_vectors=256 cpus=4" \
	"$RESULT_DIR/stdout.log"
grep -F 'root_publication=NOT_PERFORMED execution_ready=0' \
	"$RESULT_DIR/stdout.log"
grep -F 'publication_transaction=AUTHENTICATED publication_roots=8 ' \
	"$RESULT_DIR/stdout.log"
grep -F 'publication_admission=PASS successor_owned_state=1 ' \
	"$RESULT_DIR/stdout.log"
grep -F 'handoff_preflight=PASS successor_code_cpus=4 ' \
	"$RESULT_DIR/stdout.log"
grep -F 'successor_cr3_roundtrip=PASS successor_cr3_cpus=4 ' \
	"$RESULT_DIR/stdout.log"
grep -F 'successor_root_roundtrip=PASS successor_root_cpus=4 ' \
	"$RESULT_DIR/stdout.log"
grep -F 'successor_reverification=PASS successor_reverified_cpus=4 ' \
	"$RESULT_DIR/stdout.log"
grep -F "successor_koperation_probe=PASS successor_koperation_cpus=4 component_probe_fuel=$component_probe_fuel component_probe_portal=$component_probe_portal component_probe_portal_abi=$component_probe_portal_abi component_probe_idle_portal=$component_probe_idle_portal component_probe_idle_portal_abi=$component_probe_idle_portal_abi " \
	"$RESULT_DIR/stdout.log"
grep -F "successor_state_store=PASS successor_state_cpus=4 component_probe_store=$component_probe_store component_probe_store_resource=$component_probe_store_resource component_probe_store_bytes=$component_probe_store_bytes " \
	"$RESULT_DIR/stdout.log"
grep -F 'successor_idle_entry=PASS successor_idle_cpus=4 ' \
	"$RESULT_DIR/stdout.log"
grep -F 'successor_component_probe=PASS successor_component_cpus=4 ' \
	"$RESULT_DIR/stdout.log"
if test "$publication_commit" = 1; then
	grep -F 'EBPFOS_SELFHOST_SUCCESSOR_PUBLICATION_ARMED ' \
		"$RESULT_DIR/stdout.log"
	if test "$expect_workload" = 1; then
		grep -F 'EBPFOS_SELFHOST_SUCCESSOR_WORKLOAD_KVM_PASS ' \
			"$RESULT_DIR/publication-monitor.log"
		test -s "$RESULT_DIR/workload-oracle.json"
	else
		grep -F 'EBPFOS_SELFHOST_SUCCESSOR_PUBLICATION_KVM_PASS ' \
			"$RESULT_DIR/publication-monitor.log"
		test -s "$RESULT_DIR/publication-oracle.json"
	fi
fi
{
	printf 'kernel_sha256=%s\n' "$(sha256sum "$BZIMAGE" | awk '{print $1}')"
	printf 'initramfs_sha256=%s\n' "$(sha256sum "$BOOT_INITRAMFS" | awk '{print $1}')"
	printf 'runtime_sha256=%s\n' "$(sha256sum "$RUNTIME/successor-runtime.bin" | awk '{print $1}')"
	printf 'runtime_manifest_sha256=%s\n' "$(sha256sum "$RUNTIME_MANIFEST" | awk '{print $1}')"
	printf 'publication_transaction_sha256=%s\n' "$(sha256sum "$CONTRACT/root-publication-transaction.bin" | awk '{print $1}')"
	printf 'donor_contract_manifest_sha256=%s\n' "$(sha256sum "$CONTRACT/donor-contract.manifest.json" | awk '{print $1}')"
	printf 'config_lineage_sha256=%s\n' "$(sha256sum "$LINEAGE" | awk '{print $1}')"
	printf 'parent_source_commit=%s\n' "$parent_source_commit"
	printf 'parent_source_tree=%s\n' "$parent_source_tree"
	printf 'parent_tracked_dirty=%s\n' "$parent_tracked_dirty"
	printf 'kernel_source_commit=%s\n' "$kernel_source_commit"
	printf 'qemu_exit=%s\n' "$status"
	printf 'guest_exit=%s\n' "$guest_status"
	printf 'mapped_pages=%s\n' "$mapped_pages"
	printf 'percpu_instances=%s\n' "$percpu_instances"
	printf 'percpu_bpf_relocations=%s\n' "$percpu_relocations"
	printf 'allocator_pages=%s\n' "$allocator_pages"
	printf 'cpu_descriptor_roots=%s\n' "$descriptor_roots"
	printf 'boot_mm_roots=%s\n' "$boot_mm_roots"
	printf 'handoff_bridge_roots=%s\n' "$handoff_bridge_roots"
	printf 'cpus=4\nphysical_stage=PASS\n'
	if test "$expect_workload" = 1; then
		printf 'business_oracle=PASS\n'
	else
		printf 'business_oracle=NOT_EXECUTED\n'
	fi
	printf 'publication_transaction=AUTHENTICATED\npublication_roots=8\npublication_admission=PASS\nsuccessor_owned_state=1\nhandoff_preflight=PASS\nsuccessor_code_cpus=4\nsuccessor_cr3_roundtrip=PASS\nsuccessor_cr3_cpus=4\nsuccessor_root_roundtrip=PASS\nsuccessor_root_cpus=4\nsuccessor_reverification=PASS\nsuccessor_reverified_cpus=4\nsuccessor_component_probe=PASS\nsuccessor_component_cpus=4\n'
	if test "$publication_commit" = 1; then
		if test "$expect_workload" = 1; then
			# Both fields come from the monitor's read of the successor task's
			# real termination state.  A marker workload declares no status and
			# is not required to terminate, so report what was declared and
			# what was actually observed instead of a single claimed value.
			workload_exit=$(python3 -c \
				'import json,sys
o = json.load(open(sys.argv[1]))
declared = o["exit_status_declared"]
observed = o["observed_exit_status"] if o["observed_task_terminated"] else "NOT_TERMINATED"
print(f"declared={int(declared)} observed={observed}")' \
				"$RESULT_DIR/workload-oracle.json")
			printf 'successor_workload_oracle=PASS\nsuccessor_initramfs_exec=PASS\nsuccessor_exit_status=%s\nsuccessor_post_workload_survival=1\n' \
				"$workload_exit"
		else
			printf 'canonical_post_publication_execution=PASS\napplication_migration=SUCCESSOR_OWNED\n'
		fi
		printf 'root_publication=FOUR_CPU_SUCCESSOR_OWNED\npublication_samples=3\ndonor_entry_observations=0\nnative_fallback=0\nexecution_ready=0\n'
		printf '%s\n' \
			'different_digest_replacement=PRIOR_PUSHED_REGRESSION_NOT_GATED' \
			'exact_transactional_rollback=PRIOR_PUSHED_REGRESSION_NOT_GATED'
	else
		printf 'root_publication=NOT_PERFORMED\nexecution_ready=0\n'
	fi
	printf 'successor_koperation_probe=PASS\nsuccessor_koperation_cpus=4\ncomponent_probe_fuel=%s\ncomponent_probe_portal=%s\ncomponent_probe_portal_abi=%s\ncomponent_probe_descriptor=%s\ncomponent_probe_idle_portal=%s\ncomponent_probe_idle_portal_abi=%s\ncomponent_probe_idle_descriptor=%s\n' \
		"$component_probe_fuel" "$component_probe_portal" \
		"$component_probe_portal_abi" \
		"$component_probe_descriptor" "$component_probe_idle_portal" \
		"$component_probe_idle_portal_abi" \
		"$component_probe_idle_descriptor"
	printf 'successor_state_store=PASS\nsuccessor_state_cpus=4\ncomponent_probe_store=%s\ncomponent_probe_store_resource=%s\ncomponent_probe_store_identity=%s\ncomponent_probe_store_bytes=%s\n' \
		"$component_probe_store" "$component_probe_store_resource" \
		"$component_probe_store_identity" "$component_probe_store_bytes"
	printf 'component_probe_entry_state=%s\ncomponent_probe_data_loads=%s\ncomponent_probe_data_stores=%s\n' \
		"$component_probe_entry_state" "$component_probe_data_loads" \
		"$component_probe_data_stores"
	printf 'upstream_compiler_relocations_deferred=%s\n' \
		"$deferred_compiler_relocations"
	printf 'successor_idle_entry=PASS\nsuccessor_idle_cpus=4\n'
} >"$RESULT_DIR/evidence.env"
if test "$publication_commit" = 1; then
	printf '%s\n' "EBPFOS_SELFHOST_SUCCESSOR_PUBLICATION_STAGE_KVM_PASS result=$RESULT_DIR"
else
	printf '%s\n' "EBPFOS_SELFHOST_SUCCESSOR_STAGE_KVM_PASS result=$RESULT_DIR"
fi
