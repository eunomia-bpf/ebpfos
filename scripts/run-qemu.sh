#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
KERNEL=${1:-"$ROOT/kernel"}; INITRD=${2:-"$ROOT/.build/initramfs.cpio.gz"}; MODE=${3:-kvm}
RESULTS=${RESULTS:-"$ROOT/results"}; RUN_ID=${RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)}
KERNEL_OUT=${KERNEL_OUT:-"$ROOT/.build/kernel-x86_64"}
case "$KERNEL_OUT" in
	/*) ;;
	*) KERNEL_OUT="$ROOT/$KERNEL_OUT" ;;
esac
case "$INITRD" in
	/*) ;;
	*) INITRD="$ROOT/$INITRD" ;;
esac
IMAGE="$KERNEL_OUT/arch/x86/boot/bzImage"
QEMU=${QEMU:-qemu-system-x86_64}
VCPUS=${VCPUS:-4}
MEMORY_MB=${MEMORY_MB:-768}
TIMEOUT_SECONDS=${TIMEOUT_SECONDS:-300}
TIMEOUT_KILL_AFTER_SECONDS=${TIMEOUT_KILL_AFTER_SECONDS:-10}
EXPECT_BULK_PROOF=${EBPFOS_EXPECT_BULK_PROOF:-0}
EXPECT_SOURCE_GRAPH=${EBPFOS_EXPECT_SOURCE_GRAPH:-0}
TEST_SCOPE=${EBPFOS_TEST_SCOPE:-full}
KERNEL_APPEND="console=ttyS0 panic=-1 init=/init"
if [ "${KOPERATION_EXPECT_COHERENT_DRIFT:-0}" = 1 ]; then
	KERNEL_APPEND="$KERNEL_APPEND ebpfos.koperation_expect_coherent_drift=1"
fi
case "$EXPECT_BULK_PROOF" in 0|1) ;; *) echo "invalid EBPFOS_EXPECT_BULK_PROOF" >&2; exit 2 ;; esac
case "$EXPECT_SOURCE_GRAPH" in 0|1) ;; *) echo "invalid EBPFOS_EXPECT_SOURCE_GRAPH" >&2; exit 2 ;; esac
case "$TEST_SCOPE" in full|bulk-proof-kunit|component-call-kunit|hardware-root-kunit|object-state-kunit|source-component-kunit|source-state-kunit) ;; *) echo "invalid EBPFOS_TEST_SCOPE" >&2; exit 2 ;; esac
if [ "$TEST_SCOPE" = bulk-proof-kunit ] && [ "$EXPECT_BULK_PROOF" != 1 ]; then
	echo "bulk-proof-kunit scope requires EBPFOS_EXPECT_BULK_PROOF=1" >&2
	exit 2
fi
case "$VCPUS" in *[!0-9]*|'') echo "invalid VCPUS: $VCPUS" >&2; exit 2 ;; esac
[ "$VCPUS" -ge 4 ] || { echo "VCPUS must be at least 4 for the recovery admission oracle" >&2; exit 2; }
case "$MEMORY_MB" in *[!0-9]*|'') echo "invalid MEMORY_MB: $MEMORY_MB" >&2; exit 2 ;; esac
[ "$MEMORY_MB" -ge 768 ] || { echo "MEMORY_MB must be at least 768 for concurrent source and target provider state" >&2; exit 2; }
case "$TIMEOUT_SECONDS" in *[!0-9]*|'') echo "invalid TIMEOUT_SECONDS: $TIMEOUT_SECONDS" >&2; exit 2 ;; esac
[ "$TIMEOUT_SECONDS" -gt 0 ] || { echo "TIMEOUT_SECONDS must be positive" >&2; exit 2; }
case "$TIMEOUT_KILL_AFTER_SECONDS" in *[!0-9]*|'') echo "invalid TIMEOUT_KILL_AFTER_SECONDS: $TIMEOUT_KILL_AFTER_SECONDS" >&2; exit 2 ;; esac
[ "$TIMEOUT_KILL_AFTER_SECONDS" -gt 0 ] || { echo "TIMEOUT_KILL_AFTER_SECONDS must be positive" >&2; exit 2; }
case "$MODE" in
	kvm) set -- -enable-kvm -cpu host ;;
	tcg) set -- -accel tcg ;;
	*) echo "unsupported QEMU mode: $MODE" >&2; exit 2 ;;
esac
COMMAND_TEXT="$QEMU $* -nographic -no-reboot -smp $VCPUS -m ${MEMORY_MB}M -kernel $IMAGE -initrd $INITRD -append '$KERNEL_APPEND'"
. "$ROOT/scripts/result-lib.sh"; result_begin
printf 'scope=%s default_full_suite=UNCHANGED\n' "$TEST_SCOPE" >"$RESULT_DIR/scope.txt"
if ! command -v "$QEMU" >/dev/null; then result_finish blocked 2 "qemu unavailable"; exit 2; fi
if [ "$MODE" = kvm ] && { [ ! -r /dev/kvm ] || [ ! -w /dev/kvm ]; }; then result_finish blocked 2 "KVM unavailable"; exit 2; fi
if [ ! -f "$IMAGE" ]; then result_finish blocked 2 "kernel image not built"; exit 2; fi
if [ ! -f "$INITRD" ]; then result_finish blocked 2 "initramfs not built"; exit 2; fi
ADMISSION_STAMP="$KERNEL_OUT/.ebpfos-admission-profile"
if [ ! -f "$ADMISSION_STAMP" ]; then result_finish blocked 2 "admission profile stamp absent"; exit 2; fi
ADMISSION_PROFILE=$(sed -n 's/^profile=//p' "$ADMISSION_STAMP")
TEST_KERNEL=$(sed -n 's/^test_kernel=//p' "$ADMISSION_STAMP")
case "$ADMISSION_PROFILE" in
	production|fault-test) ;;
	*) result_finish blocked 2 "invalid admission profile stamp"; exit 2 ;;
esac
case "$TEST_KERNEL" in
	0|1) ;;
	*) result_finish blocked 2 "invalid test-kernel admission stamp"; exit 2 ;;
esac
sha256sum "$INITRD" >"$RESULT_DIR/initramfs.sha256"
gzip -dc "$INITRD" | cpio -t 2>/dev/null >"$RESULT_DIR/initramfs-files.txt"
if [ "$ADMISSION_PROFILE" = fault-test ]; then
	if [ ! -f "$INITRD.admission-inventory" ] ||
	   [ ! -f "$INITRD.admission-inventory-ok" ]; then
		result_finish failed 2 "signed initramfs inventory evidence absent"
		exit 1
	fi
	cp "$INITRD.admission-inventory-ok" "$RESULT_DIR/admission-inventory-ok.txt"
	sed 's#^\./##' "$RESULT_DIR/initramfs-files.txt" |
		grep '^opt/admission' >"$RESULT_DIR/initramfs-admission-paths.txt"
	cp "$INITRD.admission-inventory" "$RESULT_DIR/initramfs-admission-files.txt"
	while IFS= read -r admission_file; do
		if ! grep -Fqx "$admission_file" "$RESULT_DIR/initramfs-admission-paths.txt"; then
			result_finish failed 2 "signed initramfs inventory mismatch"
			exit 1
		fi
	done <"$RESULT_DIR/initramfs-admission-files.txt"
	if grep -Evi '^opt/admission$|^opt/admission/(metadata|policies|descriptors|signatures|objects|maps|adapters)$|^opt/admission/(package\.manifest\.json|package\.load-check\.json|signing-request\.json|ebpfos-admission-v1\.h|(metadata|policies|descriptors|signatures|objects|maps|adapters)/[^/]+)$' \
		"$RESULT_DIR/initramfs-admission-paths.txt" | grep -q .; then
		result_finish failed 2 "unexpected signed initramfs package path"
		exit 1
	fi
	if grep -Ei '(^|/)(private)(/|$)|private|root-key|\.pem$' \
		"$RESULT_DIR/initramfs-files.txt" | grep -q .; then
		result_finish failed 2 "private-key-shaped initramfs path"
		exit 1
	fi
fi
set +e
timeout --kill-after="${TIMEOUT_KILL_AFTER_SECONDS}s" "${TIMEOUT_SECONDS}s" \
	"$QEMU" "$@" -nographic -no-reboot -smp "$VCPUS" -m "${MEMORY_MB}M" \
	-kernel "$IMAGE" -initrd "$INITRD" \
	-append "$KERNEL_APPEND" </dev/null \
	>"$RESULT_DIR/stdout.log" 2>"$RESULT_DIR/stderr.log"
code=$?
set -e
cat "$RESULT_DIR/stdout.log"
bulk_counts_match()
{
	awk '
		$1 == "EBPFOS_BULK_PROOF_PASS" {
			for (i = 2; i <= NF; i++) { split($i, pair, "="); value[pair[1]] = pair[2] }
			matched = value["encodings"] == value["native_executed"] &&
				  value["encodings"] == value["simulator_state_exact"]
		}
		END { exit matched ? 0 : 1 }
	' "$RESULT_DIR/stdout.log"
}
bulk_family_counts_match()
{
	awk '
		$1 == "EBPFOS_BULK_FAMILY_PASS" {
			delete value
			for (i = 2; i <= NF; i++) { split($i, pair, "="); value[pair[1]] = pair[2] }
			if (value["encodings"] != value["native_executed"] ||
			    value["encodings"] != value["simulator_state_exact"])
				invalid = 1
			families++
		}
		END { exit !invalid && families >= 6 ? 0 : 1 }
	' "$RESULT_DIR/stdout.log"
}
fatal_reason=
if grep -Eq '^(\[[[:space:]]*[0-9]+\.[0-9]+[[:space:]]*\][[:space:]]*)?(BUG:|kernel BUG at )' "$RESULT_DIR/stdout.log"; then
	fatal_reason="kernel BUG"
elif grep -Eq '^(\[[[:space:]]*[0-9]+\.[0-9]+[[:space:]]*\][[:space:]]*)?Oops:' "$RESULT_DIR/stdout.log"; then
	fatal_reason="kernel Oops"
elif grep -Eq '^(\[[[:space:]]*[0-9]+\.[0-9]+[[:space:]]*\][[:space:]]*)?Kernel panic([ :-]|$)' "$RESULT_DIR/stdout.log"; then
	fatal_reason="kernel panic"
elif grep -Eq '^(\[[[:space:]]*[0-9]+\.[0-9]+[[:space:]]*\][[:space:]]*WARNING:|WARNING: CPU:)' "$RESULT_DIR/stdout.log"; then
	fatal_reason="kernel WARNING"
fi
if [ -n "$fatal_reason" ]; then
	result_finish failed "$code" "fatal guest log: $fatal_reason"
	exit 1
fi
if [ "$code" -ne 0 ]; then
	if [ "$code" -eq 124 ]; then
		result_finish failed "$code" "qemu timeout"
	else
		result_finish failed "$code" "qemu exited with code $code"
	fi
	exit 1
fi
if ! grep -q 'Hypervisor detected: KVM' "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "KVM marker absent"
	exit 1
fi
if [ "$TEST_SCOPE" = object-state-kunit ]; then
	for suite in ebpfos-admission ebpfos-executor-root ebpfos-kop-donor; do
		if ! grep -q "# Subtest: $suite" "$RESULT_DIR/stdout.log" ||
		   ! grep -Eq "ok [0-9]+ ${suite}[[:space:]]*$" "$RESULT_DIR/stdout.log"; then
			result_finish failed "$code" "focused KUnit suite absent: $suite"
			exit 1
		fi
	done
	if ! grep -Eq 'EBPFOS_OBJECT_COMPONENT_LOAD_PASS carrier=BPF_PROG_TYPE_RAW_TRACEPOINT attach=NONE sections=component/ebpfos_cell_v1,component/ebpfos_cell_v2,component/ebpfos_cell_fault fds=[1-9][0-9]*,[1-9][0-9]*,[1-9][0-9]*' "$RESULT_DIR/stdout.log" ||
	   ! grep -q 'EBPFOS_RETIRED_PROVIDER_ZERO_PASS' "$RESULT_DIR/stdout.log" ||
	   ! grep -q 'EBPFOS_ROLLBACK_PASS' "$RESULT_DIR/stdout.log" ||
	   ! grep -q 'EBPFOS_APP_CONTINUITY_PASS' "$RESULT_DIR/stdout.log" ||
	   ! grep -q 'EBPFOS_STATEFUL_SLICE_PASS' "$RESULT_DIR/stdout.log" ||
	   ! grep -q 'EBPFOS_FOCUSED_SCOPE_PASS scope=object-state-kunit skipped=full-suite default_full_suite=UNCHANGED' "$RESULT_DIR/stdout.log" ||
	   ! grep -q EBPFOS_TEST_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "focused object component evidence marker absent"
		exit 1
	fi
	result_finish completed "$code"
	exit 0
fi
if [ "$TEST_SCOPE" = bulk-proof-kunit ]; then
	if ! grep -q 'EBPFOS_FOCUSED_SCOPE_PASS scope=bulk-proof-kunit skipped=full-suite default_full_suite=UNCHANGED' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "focused bulk scope marker absent"
		exit 1
	fi
	for suite in ebpfos-admission ebpfos-executor-root ebpfos-kop-donor; do
		if ! grep -q "# Subtest: $suite" "$RESULT_DIR/stdout.log" ||
		   ! grep -Eq "ok [0-9]+ ${suite}[[:space:]]*$" "$RESULT_DIR/stdout.log"; then
			result_finish failed "$code" "focused KUnit suite absent: $suite"
			exit 1
		fi
	done
	if ! grep -Eq 'EBPFOS_BULK_PROOF_PROGRAM stable_id=sha256:[0-9a-f]{64} bpf_id=[1-9][0-9]* advance=[1-9][0-9]* proof_sha256=sha256:[0-9a-f]{64} verifier_log_sha256=sha256:[0-9a-f]{64} simulator_state_transition=EXACT preconditions=ENFORCED' "$RESULT_DIR/stdout.log" ||
	   ! grep -Eq 'EBPFOS_BULK_PROOF_STALE_PASS load_delta=0 expected_program_set=sha256:[0-9a-f]{64}' "$RESULT_DIR/stdout.log" ||
	   ! grep -q 'EBPFOS_BULK_NATIVE_RUNNER_REUSE_PASS sequence=rsp-zero,noncanonical-u64,next-instruction child=fixed' "$RESULT_DIR/stdout.log" ||
	   ! grep -Eq 'EBPFOS_BULK_PROOF_PASS programs=[1-9][0-9]* admitted=[1-9][0-9]* encodings=[1-9][0-9]* native_executed=[1-9][0-9]* simulator_state_exact=[1-9][0-9]* retired=[1-9][0-9]* program_set=sha256:[0-9a-f]{64} encoding_set=sha256:[0-9a-f]{64} page_claim=NOT_MADE' "$RESULT_DIR/stdout.log" ||
	   ! grep -Eq 'EBPFOS_BULK_EA_FORGED_PASS programs=[1-9][0-9]* cases=[1-9][0-9]* rip_base_nibble=XDP_ABORTED no_index_shape=XDP_ABORTED reserved_high=XDP_ABORTED' "$RESULT_DIR/stdout.log" ||
	   ! grep -Eq 'EBPFOS_BULK_MEMORY_PORTAL_PASS encodings=[1-9][0-9]* loads=[1-9][0-9]* stores=[1-9][0-9]* programs=[1-9][0-9]* arena_bytes=64 offsets=1,3,7 bytewise=YES missing_capability=XDP_ABORTED bounds=XDP_ABORTED noncanonical_base=XDP_ABORTED noncanonical_end=XDP_ABORTED writes_before_reject=0 external_memory_sha256=PRESERVED' "$RESULT_DIR/stdout.log" ||
	   ! grep -q 'EBPFOS_BULK_FAMILY_PASS family=x86.mov-immediate-gpr programs=45 encodings=65557 simulator_state_exact=65557 native_executed=65557' "$RESULT_DIR/stdout.log" ||
	   ! grep -Eq 'EBPFOS_BULK_FAMILY_PASS family=x86.lea-gpr programs=[1-9][0-9]* encodings=[1-9][0-9]* simulator_state_exact=[1-9][0-9]* native_executed=[1-9][0-9]*' "$RESULT_DIR/stdout.log" ||
	   ! grep -Eq 'EBPFOS_BULK_FAMILY_PASS family=x86.mov-memory-load-gpr programs=[1-9][0-9]* encodings=[1-9][0-9]* simulator_state_exact=[1-9][0-9]* native_executed=[1-9][0-9]*' "$RESULT_DIR/stdout.log" ||
	   ! grep -Eq 'EBPFOS_BULK_FAMILY_PASS family=x86.mov-memory-store-gpr programs=[1-9][0-9]* encodings=[1-9][0-9]* simulator_state_exact=[1-9][0-9]* native_executed=[1-9][0-9]*' "$RESULT_DIR/stdout.log" ||
	   ! grep -Eq 'EBPFOS_BULK_PROOF_NATIVE_PASS gpr_state_exact=[1-9][0-9]* rflags=[1-9][0-9]* rip_fallthrough=[1-9][0-9]* memory_guard=[1-9][0-9]* arena_state_exact=[1-9][0-9]* external_memory=PRESERVED control_effect=DECLARED_NONE rflags_ptrace_mask=TF,RF' "$RESULT_DIR/stdout.log" ||
	   ! grep -Eq 'EBPFOS_BULK_PROOF_CLOSURE_PASS semantic=sha256:[0-9a-f]{64} fragments=sha256:[0-9a-f]{64} pages=sha256:[0-9a-f]{64}' "$RESULT_DIR/stdout.log" ||
	   ! grep -Eq 'EBPFOS_BULK_PROOF_SOURCE_PASS inventory=sha256:[0-9a-f]{64} source=sha256:[0-9a-f]{64} relocations=sha256:[0-9a-f]{64} obligation_closure=sha256:[0-9a-f]{64}' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "focused bulk evidence marker absent"
		exit 1
	fi
	if ! bulk_counts_match; then
		result_finish failed "$code" "focused bulk simulator/native counts differ"
		exit 1
	fi
	if ! bulk_family_counts_match; then
		result_finish failed "$code" "focused family simulator/native counts differ"
		exit 1
	fi
	if ! grep -q EBPFOS_TEST_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "focused aggregate pass marker absent"
		exit 1
	fi
	result_finish completed "$code"
	exit 0
fi
if [ "$TEST_SCOPE" = source-component-kunit ]; then
	if ! grep -q 'EBPFOS_FOCUSED_SCOPE_PASS scope=source-component-kunit skipped=full-suite default_full_suite=UNCHANGED' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "focused source-component scope marker absent"
		exit 1
	fi
	for suite in ebpfos-admission ebpfos-executor-root ebpfos-kop-donor; do
		if ! grep -q "# Subtest: $suite" "$RESULT_DIR/stdout.log" ||
		   ! grep -Eq "ok [0-9]+ ${suite}[[:space:]]*$" "$RESULT_DIR/stdout.log"; then
			result_finish failed "$code" "focused KUnit suite absent: $suite"
			exit 1
		fi
	done
	if ! grep -q 'EBPFOS_SOURCE_COMPONENT_VERIFIER_PASS verifier=ADMITTED' "$RESULT_DIR/stdout.log" ||
	   ! grep -Eq 'EBPFOS_SOURCE_COMPONENT_PROVIDER_PASS verifier=ADMITTED bpf_id=[1-9][0-9]* section=syscall/ebpfos_source_component_call interface=sha256:[0-9a-f]{64} direct_test_run=EPERM publication=NOT_PUBLISHED xdp=VERIFIER_ADAPTER native_fallback=0' "$RESULT_DIR/stdout.log" ||
	   ! grep -Eq 'EBPFOS_SOURCE_COMPONENT_RUNTIME_PASS vectors=[1-9][0-9]* exact=[1-9][0-9]* unknown_slot=XDP_ABORTED source=sha256:[0-9a-f]{64} ir=sha256:[0-9a-f]{64} object=sha256:[0-9a-f]{64} contract=sha256:[0-9a-f]{64} vmlinux=sha256:[0-9a-f]{64} inventory=sha256:[0-9a-f]{64} imports=0 xdp=VERIFIER_ADAPTER hot_replacement_claim=NOT_MADE roles_closed=0 whole_kernel_claim=NOT_MADE native_fallback=0' "$RESULT_DIR/stdout.log" ||
	   ! grep -Eq 'EBPFOS_SOURCE_COMPONENT_RETIRE_PASS xdp_bpf_id=[1-9][0-9]* provider_bpf_id=[1-9][0-9]* state=ENOENT' "$RESULT_DIR/stdout.log" ||
	   ! grep -q EBPFOS_TEST_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "focused source-component evidence marker absent"
		exit 1
	fi
	if [ "$EXPECT_SOURCE_GRAPH" = 1 ]; then
		if ! grep -Eq 'EBPFOS_SOURCE_GRAPH_PORTAL_PASS graph=[^ ]+ tus=2 import=LLVM_DISCOVERED provider=canonical-bpf caller=canonical-bpf vectors_pre=[1-9][0-9]* vectors_post=[1-9][0-9]* epoch=1->2 old_prog_id=[1-9][0-9]* new_prog_id=[1-9][0-9]* provider_image=sha256:[0-9a-f]{64} caller_image=sha256:[0-9a-f]{64} alpha=EXACT rollback=BURNED:1 failed_id=RETIRED:1 old_id=RETIRED:1 method_mismatch=EINVAL instance_replacement=SAME_IMAGE concurrent_pre=[1-9][0-9]* concurrent_post=[1-9][0-9]* active_before=[1-9][0-9]* active_at_publication=[1-9][0-9]* entries_at_publication=[1-9][0-9]* entries_final=[1-9][0-9]* old_reentry=0 mixed=0 errors=0 hold_iterations=[1-9][0-9]* topology=publisher-cpu0,workers-cpu1-3 context=SLEEPABLE_ONLY native_fallback=0 roles_closed=0 hardware_root_claim=NOT_MADE' "$RESULT_DIR/stdout.log"; then
			result_finish failed "$code" "focused source-graph portal marker absent"
			exit 1
		fi
	elif ! grep -Eq 'EBPFOS_SOURCE_COMPONENT_PORTAL_PASS provider=canonical-bpf component=[^ ]+ methods=[1-9][0-9]* vectors_pre=[1-9][0-9]* vectors_post=[1-9][0-9]* epoch=1->2 old_prog_id=[1-9][0-9]* new_prog_id=[1-9][0-9]* interface=sha256:[0-9a-f]{64} object=sha256:[0-9a-f]{64} load_image=sha256:[0-9a-f]{64} alpha=EXACT rollback=BURNED:1 failed_id=RETIRED:1 old_id=RETIRED:1 method_mismatch=ENOENT direct_test_run=EPERM instance_replacement=SAME_IMAGE code_hot_swap_claim=NOT_MADE concurrent_calls=NOT_TESTED xdp=VERIFIER_ADAPTER_ONLY native_fallback=0 roles_closed=0 hardware_root_claim=NOT_MADE' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "focused source-component portal marker absent"
		exit 1
	fi
	result_finish completed "$code"
	exit 0
fi
if [ "$TEST_SCOPE" = source-state-kunit ]; then
	if ! grep -q 'EBPFOS_FOCUSED_SCOPE_PASS scope=source-state-kunit skipped=full-suite default_full_suite=UNCHANGED' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "focused source-state scope marker absent"
		exit 1
	fi
	for suite in ebpfos-admission ebpfos-executor-root ebpfos-kop-donor; do
		if ! grep -q "# Subtest: $suite" "$RESULT_DIR/stdout.log" ||
		   ! grep -Eq "ok [0-9]+ ${suite}[[:space:]]*$" "$RESULT_DIR/stdout.log"; then
			result_finish failed "$code" "focused KUnit suite absent: $suite"
			exit 1
		fi
	done
	if ! grep -Eq 'EBPFOS_SOURCE_STATE_PORTAL_PASS component=[^ ]+ global=byte_rev_table source=LLVM_BOUND provider=canonical-bpf caller=canonical-bpf arena_bytes=[1-9][0-9]* vectors_pre=[1-9][0-9]* vectors_post=[1-9][0-9]* epoch=1->2 old_prog_id=[1-9][0-9]* old_map_id=[1-9][0-9]* new_prog_id=[1-9][0-9]* new_map_id=[1-9][0-9]* provider_image=sha256:[0-9a-f]{64} caller_image=sha256:[0-9a-f]{64} alpha=sha256:[0-9a-f]{64} rollback=BURNED:1 failed_prog_id=RETIRED:1 failed_map_id=RETIRED:1 old_prog_id_retired=1 old_map_id_retired=1 method_mismatch=EINVAL instance_replacement=SAME_IMAGE_AND_STATE concurrent_calls=NOT_TESTED context=SLEEPABLE_ONLY native_fallback=0 roles_closed=0 hardware_root_claim=NOT_MADE' "$RESULT_DIR/stdout.log" ||
	   ! grep -q EBPFOS_TEST_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "focused source-state portal marker absent"
		exit 1
	fi
	result_finish completed "$code"
	exit 0
fi
if [ "$TEST_SCOPE" = component-call-kunit ]; then
	if ! grep -q 'EBPFOS_FOCUSED_SCOPE_PASS scope=component-call-kunit skipped=full-suite default_full_suite=UNCHANGED' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "focused component-call scope marker absent"
		exit 1
	fi
	for suite in ebpfos-admission ebpfos-executor-root ebpfos-kop-donor; do
		if ! grep -q "# Subtest: $suite" "$RESULT_DIR/stdout.log" ||
		   ! grep -Eq "ok [0-9]+ ${suite}[[:space:]]*$" "$RESULT_DIR/stdout.log"; then
			result_finish failed "$code" "focused KUnit suite absent: $suite"
			exit 1
		fi
	done
	if ! grep -Eq 'EBPFOS_COMPONENT_CALL_PROFILE_PASS verifier=ADMITTED portal=SYNCHRONOUS frame=304 resources=STATELESS_OR_ONE_FROZEN_READONLY_ARRAY state_map=SEALED_HASH_BOUND direct_test_run=EPERM bad_map_flags=EINVAL unfrozen_map=EPERM state_write=VERIFIER_EACCES epoch=1->2 roles=3 old_prog_id=[1-9][0-9]* new_prog_id=[1-9][0-9]* root_state_old=0x[0-9a-f]+ root_state_new=0x[0-9a-f]+ alpha=[0-9a-f]{64} alpha_equivalent=EXACT application_memory=EXACT application_pre=[1-9][0-9]* application_post=[1-9][0-9]* application_operations=[1-9][0-9]* cr3_before=0x[0-9a-f]+ cr3_after=0x[0-9a-f]+ activation=NOT_READY retirement=NOT_CLAIMED method_mismatch=ENOENT discriminator_mismatch=EACCES input_write=VERIFIER_EACCES rollback=BURNED:3 candidate_ids=RETIRED:3 old_ids=RETIRED:3 instance_replacement=SAME_IMAGES native_fallback=0 roles_closed=0 hardware_root_claim=NOT_MADE context=SLEEPABLE_ONLY atomic_irq_coverage=NOT_MADE' "$RESULT_DIR/stdout.log" ||
	   ! grep -q EBPFOS_TEST_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "focused component-call evidence marker absent"
		exit 1
	fi
	result_finish completed "$code"
	exit 0
fi
if [ "$TEST_SCOPE" = hardware-root-kunit ]; then
	if ! grep -q 'EBPFOS_HARDWARE_ROOT_DOMAIN_PASS executor_root_meta_kfuncs=ALLOWED koperation_unflagged=ENOENT koperation_provider=ENOENT koperation_meta=ENOENT component_non_koperation=EACCES' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "hardware-root kfunc-domain marker absent"
		exit 1
	fi
	if ! grep -q 'EBPFOS_FOCUSED_SCOPE_PASS scope=hardware-root-kunit skipped=full-suite default_full_suite=UNCHANGED' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "focused hardware-root scope marker absent"
		exit 1
	fi
	for suite in ebpfos-admission ebpfos-executor-root ebpfos-kop-donor; do
		if ! grep -q "# Subtest: $suite" "$RESULT_DIR/stdout.log" ||
		   ! grep -Eq "ok [0-9]+ ${suite}[[:space:]]*$" "$RESULT_DIR/stdout.log"; then
			result_finish failed "$code" "focused KUnit suite absent: $suite"
			exit 1
		fi
	done
	if [ "$(grep -Ec 'EBPFOS_HARDWARE_ROOT_ROLE_PASS index=[012] control_register=cr[34] semantic_sha256=[0-9a-f]{64} semantic_set_sha256=[0-9a-f]{64} load_image_sha256=sha256:[0-9a-f]{64} capability=0x8 effect=0x40 old_prog_id=[1-9][0-9]* new_prog_id=[1-9][0-9]* machine_reads=[12] machine_writes=[01] jited_bytes=[1-9][0-9]* output=EXACT' "$RESULT_DIR/stdout.log")" -ne 3 ] ||
	   ! grep -Eq 'EBPFOS_HARDWARE_ROOT_ROLE_PASS index=0 control_register=cr3 .* machine_reads=2 machine_writes=1 .* output=EXACT' "$RESULT_DIR/stdout.log" ||
	   ! grep -Eq 'EBPFOS_HARDWARE_ROOT_ROLE_PASS index=1 control_register=cr3 .* machine_reads=1 machine_writes=0 .* output=EXACT' "$RESULT_DIR/stdout.log" ||
	   ! grep -Eq 'EBPFOS_HARDWARE_ROOT_ROLE_PASS index=2 control_register=cr4 .* machine_reads=1 machine_writes=0 .* output=EXACT' "$RESULT_DIR/stdout.log" ||
	   ! grep -Eq 'EBPFOS_HARDWARE_ROOT_TRANSACTION_PASS table=DECLARATIVE transaction=EXECUTOR_ROOT_RCU_BUNDLE verifier=ADMITTED roles=3 atomic_role_set=3 epoch=1->2 privileged_effects=CR3_SAME_ROOT_WRITE,CR3_ROOT_OBSERVE,CR4_CONTROL_OBSERVE machine_reads=4 machine_writes=1 jited_bytes=[1-9][0-9]* machine_state_before_after=EXACT wrong_state=3xESTALE_PRE_EFFECT rollback=BURNED:3 candidate_retired=3 old_retired=3 publication=ONE_EPOCH instance_replacement=SAME_IMAGES native_fallback=0 execution_proof_complete=false roles_closed=0 hardware_root_claim=NOT_MADE context=SLEEPABLE_ONLY irq=REQUIRED_UNIMPLEMENTED dma=REQUIRED_UNIMPLEMENTED device=REQUIRED_UNIMPLEMENTED' "$RESULT_DIR/stdout.log" ||
	   ! grep -q EBPFOS_TEST_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "focused hardware-root evidence marker absent"
		exit 1
	fi
	result_finish completed "$code"
	exit 0
fi
if [ "$ADMISSION_PROFILE" = production ]; then
	if ! grep -q EBPFOS_STATEFUL_SLICE_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "stateful slice marker absent"
		exit 1
	fi
	if ! grep -q EBPFOS_REAL_FILE_ROUTE_SMOKE_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "real file route smoke marker absent"
		exit 1
	fi
fi
if ! grep -q EBPFOS_PROVIDER_VERIFIER_KVM_PASS "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "provider verifier marker absent"
	exit 1
fi
if [ "$ADMISSION_PROFILE" = production ]; then
	if ! grep -q EBPFOS_REAL_FILE_V1_REPLACE_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "real file V1 replacement marker absent"
		exit 1
	fi
fi
if ! grep -q EBPFOS_BUSYBOX_4OFD_PASS "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "stock BusyBox four-OFD marker absent"
	exit 1
fi
if ! grep -q EBPFOS_STREAMING_CATCHUP_PASS "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "streaming catch-up marker absent"
	exit 1
fi
if ! grep -q EBPFOS_STREAMING_BOUNDED_FREEZE_PASS "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "bounded streaming freeze marker absent"
	exit 1
fi
if ! grep -q EBPFOS_REAL_FILE_STREAMING_REPLACE_PASS "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "streaming file replacement marker absent"
	exit 1
fi
if ! grep -q 'EBPFOS_KOPERATION_EXECUTION_PASS transaction=.* attempts=1 commits=1 rejects=2 verifier=ADMITTED simulator_low32=EXACT proof_exact64=BOUND native_shadow64=EXACT return_abi=kernel-rethunk' "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "KOperation verifier/native differential marker absent"
	exit 1
fi
if ! grep -q 'EBPFOS_KOPERATION_FORGED_SHADOW_PASS verifier=ADMITTED native_attempts=0 transaction=BURNED' "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "KOperation forged-shadow rollback marker absent"
	exit 1
fi
if ! grep -q 'EBPFOS_KOPERATION_FORGED_PROOF_PASS verifier=ADMITTED same_shape=1 wrong_state=1 exact_expansion=REJECT native_attempts=0 transaction=BURNED' "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "KOperation forged-proof rollback marker absent"
	exit 1
fi
if ! grep -q 'EBPFOS_MVP_ROOT_AUTHORITY_PASS request_ceiling=REJECT active_staged_union=ENFORCED test_staged_grant=1 admission_binding=NOT_IMPLEMENTED grant=BURNED active_epoch=40' "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "MVP root authority-amplification rejection absent"
	exit 1
fi
if ! grep -q 'EBPFOS_MVP_ROOT_WRITER_SERIALIZATION_PASS races=64 participants=2 success_per_epoch=1 reject_per_epoch=1 last_epoch=164 primitive=bpf-spin-lock epoch_compare=LOCKED' "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "MVP root concurrent writer serialization marker absent"
	exit 1
fi
if ! grep -Eq 'EBPFOS_MVP_ROOT_READER_ATOMIC_PASS readers=4 pre=[1-9][0-9]* post=[1-9][0-9]* engaged=[1-9][0-9]* mixed=0 lock=bpf-spin-lock' "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "MVP root locked reader atomicity marker absent"
	exit 1
fi
if ! grep -Eq 'EBPFOS_MVP_ROOT_MIXED_MUTANT_PASS readers=4 mixed=[1-9][0-9]* unsafe_image=REJECTED_AS_PUBLICATION' "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "MVP root mixed-state mutant engagement absent"
	exit 1
fi
if ! grep -Eq 'EBPFOS_MVP_ROOT_REGISTRY_PASS writer_bpf_id=[1-9][0-9]* reader_bpf_id=[1-9][0-9]* map_bpf_id=[1-9][0-9]* ids_retired=3 role_artifacts_admitted=0 role_upgrade=0 hardware_root_claim=NOT_MADE roles_closed=0' "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "MVP root registry-only boundary marker absent"
	exit 1
fi
if [ "${KOPERATION_EXPECT_COHERENT_DRIFT:-0}" = 1 ]; then
	if ! grep -q 'EBPFOS_KOPERATION_COHERENT_DRIFT_PASS clean_manifest=1 prepare_native_mismatch=1 invalid_proof_fd=1 kernel_commitment=REJECT proof_lookup=NOT_REACHED proof_runtime=0 drift_attempt_delta=0 drift_commit_delta=0 drift_reject_delta=1 transaction=BURNED' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "KOperation coherent-drift rejection marker absent"
		exit 1
	fi
else
	if ! grep -q 'EBPFOS_KOPERATION_CR3_RELOAD_FORGED_OPERAND_PASS verifier=ADMITTED native_attempts=0 transaction=BURNED' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "KOperation CR3-reload forged-operand rollback marker absent"
		exit 1
	fi
	if ! grep -q 'EBPFOS_KOPERATION_CR3_RELOAD_FORGED_PROOF_PASS verifier=ADMITTED wrong_state=1 exact_expansion=REJECT native_attempts=0 transaction=BURNED' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "KOperation CR3-reload forged-proof rollback marker absent"
		exit 1
	fi
	if ! grep -q 'EBPFOS_KOPERATION_CR3_RELOAD_REQUEST_COMMITMENT_PASS verifier=ADMITTED request_local=1 native_hash=REJECT native_attempts=0 transaction=BURNED' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "KOperation CR3-reload request-commitment rollback marker absent"
		exit 1
	fi
	if ! grep -q 'EBPFOS_KOPERATION_CR3_RELOAD_PASS operation=page-table.reload-cr3-root transaction=.* attempts=2 commits=2 rejects=5 verifier=ADMITTED simulator_low32=EXACT proof_exact64=BOUND effect_commitment=EXACT native_before_after64=EXACT effect=CURRENT_HARDWARE_CR3_CONTEXT_NON_GLOBAL_INVALIDATE tlb_oracle=ARCHITECTURAL_NOT_STALE_TRANSLATION linux_flush_tlb_local=NOT_CLAIMED pti_companion_asid=NOT_MODELED cr4_pcide=[01] cr4_pge=[01] cr3_noflush=0 cpu_before=\([0-9][0-9]*\) cpu_after=\1 preempt=DISABLED single_execution_point=mov-to-cr3 return_abi=kernel-rethunk' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "KOperation CR3-reload execution marker absent"
		exit 1
	fi
fi
if [ "$EXPECT_BULK_PROOF" = 1 ]; then
	if ! grep -Eq 'EBPFOS_BULK_PROOF_PROGRAM stable_id=sha256:[0-9a-f]{64} bpf_id=[1-9][0-9]* advance=[1-9][0-9]* proof_sha256=sha256:[0-9a-f]{64} verifier_log_sha256=sha256:[0-9a-f]{64} simulator_state_transition=EXACT preconditions=ENFORCED' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "bulk verifier program evidence absent"
		exit 1
	fi
	if ! grep -Eq 'EBPFOS_BULK_PROOF_STALE_PASS load_delta=0 expected_program_set=sha256:[0-9a-f]{64}' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "bulk stale-program rejection absent"
		exit 1
	fi
	if ! grep -q 'EBPFOS_BULK_NATIVE_RUNNER_REUSE_PASS sequence=rsp-zero,noncanonical-u64,next-instruction child=fixed' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "bulk persistent native-runner evidence absent"
		exit 1
	fi
	if ! grep -Eq 'EBPFOS_BULK_PROOF_PASS programs=[1-9][0-9]* admitted=[1-9][0-9]* encodings=[1-9][0-9]* native_executed=[1-9][0-9]* simulator_state_exact=[1-9][0-9]* retired=[1-9][0-9]* program_set=sha256:[0-9a-f]{64} encoding_set=sha256:[0-9a-f]{64} page_claim=NOT_MADE' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "bulk verifier/native batch summary absent"
		exit 1
	fi
	if ! bulk_counts_match; then
		result_finish failed "$code" "bulk simulator/native/encoding counts differ"
		exit 1
	fi
	if ! bulk_family_counts_match; then
		result_finish failed "$code" "family simulator/native counts differ"
		exit 1
	fi
	if ! grep -q 'EBPFOS_BULK_FAMILY_PASS family=x86.mov-immediate-gpr programs=45 encodings=65557 simulator_state_exact=65557 native_executed=65557' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "exact MOV-immediate family counts absent"
		exit 1
	fi
	if ! grep -Eq 'EBPFOS_BULK_FAMILY_PASS family=x86.lea-gpr programs=[1-9][0-9]* encodings=[1-9][0-9]* simulator_state_exact=[1-9][0-9]* native_executed=[1-9][0-9]*' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "LEA family counts absent"
		exit 1
	fi
	for family in x86.mov-memory-load-gpr x86.mov-memory-store-gpr; do
		if ! grep -Eq "EBPFOS_BULK_FAMILY_PASS family=$family programs=[1-9][0-9]* encodings=[1-9][0-9]* simulator_state_exact=[1-9][0-9]* native_executed=[1-9][0-9]*" "$RESULT_DIR/stdout.log"; then
			result_finish failed "$code" "MOV memory family counts absent: $family"
			exit 1
		fi
	done
	if ! grep -Eq 'EBPFOS_BULK_EA_FORGED_PASS programs=[1-9][0-9]* cases=[1-9][0-9]* rip_base_nibble=XDP_ABORTED no_index_shape=XDP_ABORTED reserved_high=XDP_ABORTED' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "LEA forged-state rejection marker absent"
		exit 1
	fi
	if ! grep -Eq 'EBPFOS_BULK_MEMORY_PORTAL_PASS encodings=[1-9][0-9]* loads=[1-9][0-9]* stores=[1-9][0-9]* programs=[1-9][0-9]* arena_bytes=64 offsets=1,3,7 bytewise=YES missing_capability=XDP_ABORTED bounds=XDP_ABORTED noncanonical_base=XDP_ABORTED noncanonical_end=XDP_ABORTED writes_before_reject=0 external_memory_sha256=PRESERVED' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "MOV memory portal oracle absent"
		exit 1
	fi
	if ! grep -Eq 'EBPFOS_BULK_PROOF_NATIVE_PASS gpr_state_exact=[1-9][0-9]* rflags=[1-9][0-9]* rip_fallthrough=[1-9][0-9]* memory_guard=[1-9][0-9]* arena_state_exact=[1-9][0-9]* external_memory=PRESERVED control_effect=DECLARED_NONE rflags_ptrace_mask=TF,RF' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "bulk native state oracle absent"
		exit 1
	fi
	if ! grep -Eq 'EBPFOS_BULK_PROOF_CLOSURE_PASS semantic=sha256:[0-9a-f]{64} fragments=sha256:[0-9a-f]{64} pages=sha256:[0-9a-f]{64}' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "bulk semantic/fragment closure absent"
		exit 1
	fi
	if ! grep -Eq 'EBPFOS_BULK_PROOF_SOURCE_PASS inventory=sha256:[0-9a-f]{64} source=sha256:[0-9a-f]{64} relocations=sha256:[0-9a-f]{64} obligation_closure=sha256:[0-9a-f]{64}' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "bulk source/relocation closure absent"
		exit 1
	fi
fi
if [ "$ADMISSION_PROFILE" = fault-test ]; then
	if [ "$TEST_KERNEL" = 1 ]; then
		if ! grep -q 'EBPFOS_KOP_PROOF_CFG_PASS forward_escape=errno:22,log:proof-region-0-to-2,emitter-delta:0 backward_escape=errno:22,log:proof-region-0-to-minus-1,emitter-delta:0 jump_to_call=errno:22,log:pair-single-entry-3-to-5,emitter-delta:0 interpreter_fallback=REJECT' "$RESULT_DIR/stdout.log"; then
			result_finish failed "$code" "KOperation proof-CFG rejection marker absent"
			exit 1
		fi
		if ! grep -Eq 'EBPFOS_KOP_DONOR_RUNTIME_PASS btf_id=[1-9][0-9]* prog_id=[1-9][0-9]* verifier=ADMITTED jit_native=EXECUTED retval=256 malformed_payload=REJECT native_shape=REJECT kfunc_bypass=REJECT roles_closed=0 mvp_component=NOT_CLAIMED' "$RESULT_DIR/stdout.log"; then
			result_finish failed "$code" "donor-derived KOperation runtime marker absent"
			exit 1
		fi
		if ! grep -q '# Subtest: ebpfos-kop-donor' "$RESULT_DIR/stdout.log" ||
		   ! grep -Eq 'ok [0-9]+ ebpfos-kop-donor[[:space:]]*$' "$RESULT_DIR/stdout.log"; then
			result_finish failed "$code" "donor-derived KOperation KUnit suite absent"
			exit 1
		fi
	fi
	if ! grep -q 'EBPFOS_EXECUTOR_ROOT_REJECT_PASS case=unsealed-program' "$RESULT_DIR/stdout.log" ||
	   ! grep -q 'EBPFOS_EXECUTOR_ROOT_REJECT_PASS case=wrong-map-identity' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "executor-root publisher identity rejection marker absent"
		exit 1
	fi
	if ! grep -q 'EBPFOS_EXECUTOR_ROOT_SOURCE_PASS epoch=1 roles=2 admission=SIGNED' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "signed executor-root source marker absent"
		exit 1
	fi
	if ! grep -q 'EBPFOS_EXECUTOR_PORTAL_AUTH_PASS caller=SEALED import_cache=IMMUTABLE_COPY external_update=EPERM bpf_map_mutation=VERIFIER_DENIED caller_read=DENIED caller_publish=DENIED provider_recursion=VERIFIER_REJECTED missing_role=ENOENT stale_epoch=ESTALE' "$RESULT_DIR/stdout.log" ||
	   ! grep -q 'EBPFOS_EXECUTOR_PORTAL_TYPE_PASS abi=REJECT context=REJECT schema=REJECT contract=REJECT typed_output=NOT_YET_PROVEN status=SEPARATE' "$RESULT_DIR/stdout.log" ||
	   ! grep -q 'EBPFOS_EXECUTOR_PORTAL_LOAD_REJECT_PASS helper_mutation_errno=EACCES repeated_map_relocations=ACCEPTED direct_store_errno=EACCES atomic_store_errno=EACCES unknown_map_errno=ENOEXEC provider_recursion_errno=EACCES verifier_log=REQUIRED' "$RESULT_DIR/stdout.log" ||
	   ! grep -Eq 'EBPFOS_EXECUTOR_PORTAL_TYPED_PASS epoch=2 prog_id=[1-9][0-9]* result=1024 visible_size=1024 payload_sha256=sha256:[0-9a-f]{64}' "$RESULT_DIR/stdout.log" ||
	   ! grep -q 'EBPFOS_EXECUTOR_PORTAL_METHOD_PASS sealed_method=READ requested_op=WRITE errno=EACCES engagement=0 map_digest=UNCHANGED valid_read=PASS' "$RESULT_DIR/stdout.log" ||
	   ! grep -q 'EBPFOS_EXECUTOR_PORTAL_ROLLBACK_PASS epoch=2 provider=v1 grants=BURNED candidate_ids=RETIRED typed_read=UNCHANGED' "$RESULT_DIR/stdout.log" ||
	   ! grep -Eq 'EBPFOS_EXECUTOR_PORTAL_ATOMIC_PASS epoch=2->3 old_prog_id=[1-9][0-9]* new_prog_id=[1-9][0-9]* pre=[1-9][0-9]* post=[1-9][0-9]* old_active_before=[1-9][0-9]* old_active_after=[1-9][0-9]* old_active_current_after=[0-9]+ retired_epoch=3 old_entries_before=[1-9][0-9]* old_entries_at_publication=[1-9][0-9]* old_entries_after=[1-9][0-9]* old_active_final=0 old_entries_drained=[1-9][0-9]* old_entries_final=[1-9][0-9]* old_entry_delta=0 old_reentry=0 old_after_publish=[0-9]+ old_map_rehashes=0 target_map_rehashes_before=0 target_map_rehashes_after=0 diagnostic_only=1 mixed=0 errors=0 typed_payload_sha256=sha256:[0-9a-f]{64} identity=CODE_REPLACEMENT load_image=DIFFERENT old_load_image_sha256=sha256:[0-9a-f]{64} new_load_image_sha256=sha256:[0-9a-f]{64} state_equivalence=ALPHA_READ_EXACT provider_workload=CANONICAL_BPF_BOUNDED hold_iterations=40960 topology=publisher-cpu0,workers-cpu1-3 affinity=PINNED cpus=4 evidence=POST_PUBLICATION_RETIREMENT_FENCE_AND_MONOTONIC_ENTRY_COUNTERS' "$RESULT_DIR/stdout.log" ||
	   ! grep -q 'EBPFOS_EXECUTOR_PORTAL_LIFETIME_PASS old_active=DRAINED old_reentry=0 old_instance=RETIRED after_callers=STOPPED active_instance=HELD_BY_ROOT' "$RESULT_DIR/stdout.log" ||
	   ! grep -Eq 'EBPFOS_EXECUTOR_PORTAL_POLICY_ROTATION_PASS generation=2->3 stale_previous=ESTALE old_caller=EPERM_PRE_RUN old_caller_engagement=0 new_caller_old_provider=ESTALE epoch=3->4 provider_prog_id=[1-9][0-9]* typed_payload_sha256=sha256:[0-9a-f]{64} alpha_read=EXACT old_ids=RETIRED' "$RESULT_DIR/stdout.log" ||
	   ! grep -q 'eBPFOS meta-component manifests are immutable after admission' "$RESULT_DIR/stdout.log" ||
	   ! grep -q 'eBPFOS meta-component manifest map values are verifier read-only' "$RESULT_DIR/stdout.log" ||
	   ! grep -q 'eBPFOS provider programs cannot call kernel functions' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "executor-root synchronous portal marker absent"
		exit 1
	fi
	if ! grep -q 'EBPFOS_EXECUTOR_ROOT_REJECT_PASS case=partial-relabel-stale grants=FRESH' "$RESULT_DIR/stdout.log" ||
	   ! grep -q 'EBPFOS_EXECUTOR_ROOT_REJECT_PASS case=authority-amplification' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "executor-root rejection marker absent"
		exit 1
	fi
	if ! grep -q 'EBPFOS_EXECUTOR_ROOT_ROLLBACK_PASS grants=BURNED epoch=1 ids=RETIRED' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "executor-root rollback marker absent"
		exit 1
	fi
	if ! grep -Eq 'EBPFOS_EXECUTOR_ROOT_ATOMIC_PASS epoch=1->2 roles=2 pre=[1-9][0-9]* post=[1-9][0-9]* mixed=0 errors=0 linearization=RCU_BUNDLE_POINTER' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "executor-root concurrent atomic marker absent"
		exit 1
	fi
	if ! grep -q 'EBPFOS_EXECUTOR_ROOT_LIFETIME_PASS old=RETIRED active=HELD_BY_ROOT' "$RESULT_DIR/stdout.log" ||
	   ! grep -q 'EBPFOS_EXECUTOR_ROOT_BOUNDARY roles_closed=0 hardware_root_claim=NOT_MADE syscall_or_device_policy=NATIVE_NONE admission=SIGNED portal_context=SLEEPABLE_ONLY atomic_irq_coverage=NOT_MADE' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "executor-root lifetime/boundary marker absent"
		exit 1
	fi
	if ! grep -q EBPFOS_SIGNED_ADMISSION_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "signed admission marker absent"
		exit 1
	fi
	if ! grep -q EBPFOS_STATE_ADAPTER_SEAL_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "signed state-adapter seal marker absent"
		exit 1
	fi
	if ! grep -q EBPFOS_STATE_ADAPTER_TARGET_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "signed state-adapter target marker absent"
		exit 1
	fi
	if ! grep -q EBPFOS_SPLIT_PRIVATE_CONVERT_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "split private-conversion marker absent"
		exit 1
	fi
	if ! grep -q EBPFOS_SPLIT_PRIVATE_READER_PARTIAL_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "split reader-partial engagement marker absent"
		exit 1
	fi
	if ! grep -q EBPFOS_SPLIT_PRIVATE_WRITER_PARTIAL_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "split writer-partial engagement marker absent"
		exit 1
	fi
	if ! grep -q EBPFOS_SPLIT_PRIVATE_COPYOUT_ROLLBACK_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "split conversion copyout-rollback marker absent"
		exit 1
	fi
	if ! grep -q 'EBPFOS_SPLIT_HOT_PRECOMMIT_ROLLBACK_PASS result=ECANCELED grants=BURNED,BURNED alpha_exact=1' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "split hot precommit-rollback marker absent"
		exit 1
	fi
	if ! grep -q 'EBPFOS_SPLIT_HOT_PUBLISH_PASS .*grants=CONSUMED,CONSUMED .*pair_swap=atomic mixed_roles=0' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "split hot atomic-publication marker absent"
		exit 1
	fi
	if ! grep -q 'EBPFOS_SPLIT_HOT_CONTINUITY_PASS append_ops=1024 read_ops=1024 exact_bytes=1 exact_accounting=1 append_span=1 read_span=1 .*old_ids=ENOENT zero_later_old_calls=1 native_delta=0' "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "split hot concurrent-continuity marker absent"
		exit 1
	fi
	if ! grep -q EBPFOS_SPLIT_PAIR_SEAL_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "signed split-pair seal marker absent"
		exit 1
	fi
	if ! grep -q EBPFOS_SPLIT_PAIR_PUBLISH_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "signed split-pair publish marker absent"
		exit 1
	fi
	if ! grep -q EBPFOS_SPLIT_STATE_IMPORT_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "split state import marker absent"
		exit 1
	fi
	if ! grep -q EBPFOS_SPLIT_DISPATCH_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "split dispatch marker absent"
		exit 1
	fi
	if ! grep -q EBPFOS_SPLIT_REPAIR_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "split reader repair marker absent"
		exit 1
	fi
	if ! grep -q EBPFOS_SPLIT_LINEAGE_RETIRE_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "split lineage retirement marker absent"
		exit 1
	fi
	if ! grep -q EBPFOS_SPLIT_CHECKPOINT_SEAL_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "split checkpoint seal marker absent"
		exit 1
	fi
	if ! grep -q EBPFOS_SPLIT_CHECKPOINT_RESTORE_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "split checkpoint restore marker absent"
		exit 1
	fi
	if ! grep -q EBPFOS_SPLIT_RESTORE_ROLLBACK_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "split restore rollback marker absent"
		exit 1
	fi
	if ! grep -q EBPFOS_SIGNED_PROFILE_ISOLATION_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "signed profile isolation marker absent"
		exit 1
	fi
else
	if ! grep -q EBPFOS_REAL_FILE_V1_TO_V2_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "live V1-to-V2 marker absent"
		exit 1
	fi
fi
if ! grep -q EBPFOS_RECOVERY_ADMISSION_PASS "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "recovery admission marker absent"
	exit 1
fi
if ! grep -q EBPFOS_RECOVERY_FORENSIC_PASS "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "recovery forensic marker absent"
	exit 1
fi
if ! grep -q EBPFOS_RECOVERY_E4_PASS "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "fresh E4 recovery marker absent"
	exit 1
fi
if ! grep -q EBPFOS_RECOVERY_RETIRE_PASS "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "recovery retirement marker absent"
	exit 1
fi
if [ "$ADMISSION_PROFILE" = production ]; then
	if ! grep -q EBPFOS_FILE_REFINEMENT_GATE_PASS "$RESULT_DIR/stdout.log"; then
		result_finish failed "$code" "file refinement gate marker absent"
		exit 1
	fi
fi
if ! grep -q EBPFOS_TEST_PASS "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "aggregate pass marker absent"
	exit 1
fi
result_finish completed "$code"
