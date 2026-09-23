#!/bin/sh
# SPDX-License-Identifier: MIT
# The acceptance gate must run every declared workload through one successor
# stage per workload, each with its own result directory, and must stop at the
# first stage failure.  A stub `make` records the invocations so the sequencing
# is checked without a real multi-hour KVM run.
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
tmp=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-kvm-test-busybox.XXXXXX")
trap 'rm -rf -- "$tmp"' EXIT HUP INT TERM

fixtures="$tmp/workloads.json"
cat >"$fixtures" <<'JSON'
{"artifact_kind":"ebpfos-successor-workload-fixtures","format_version":1,
 "runtime_proof":false,"requirements":{"busybox_applets":["echo","cat"]},
 "workloads":[{"id":"busybox-echo"},{"id":"busybox-cat-hello"}]}
JSON

stub="$tmp/bin"
mkdir -p "$stub"
cat >"$stub/make" <<'SH'
#!/bin/sh
log=${KVM_TEST_STUB_LOG:?}
workload=
result=
for argument in "$@"; do
	case $argument in
		SELFHOST_SUCCESSOR_WORKLOAD_ID=*) workload=${argument#*=} ;;
		SELFHOST_STAGE_RESULT=*) result=${argument#*=} ;;
	esac
done
printf 'workload=%s result=%s\n' "$workload" "$result" >>"$log"
test "$workload" != busybox-cat-hello || exit "${KVM_TEST_STUB_FAIL:-0}"
SH
chmod +x "$stub/make"

log="$tmp/invocations.log"
run () {
	PATH="$stub:$PATH" KVM_TEST_STUB_LOG="$log" \
		SELFHOST_SUCCESSOR_WORKLOAD_FIXTURES="$fixtures" \
		SELFHOST_KVM_TEST_RUNS="$tmp/runs" \
		"$root/scripts/run-kvm-test-busybox.sh"
}

run >"$tmp/stdout" 2>"$tmp/stderr"
test "$(wc -l <"$log")" -eq 2
grep -q '^workload=busybox-echo result=.*/runs/busybox-echo$' "$log"
grep -q '^workload=busybox-cat-hello result=.*/runs/busybox-cat-hello$' "$log"
grep -q 'EBPFOS_KVM_TEST_BUSYBOX_PASS workloads=2 ' "$tmp/stdout"

: >"$log"
set +e
KVM_TEST_STUB_FAIL=1 run >"$tmp/stdout" 2>"$tmp/stderr"
status=$?
set -e
# The second workload fails, so the gate stops there and never claims a pass.
test "$status" -ne 0
test "$(wc -l <"$log")" -eq 2
! grep -q EBPFOS_KVM_TEST_BUSYBOX_PASS "$tmp/stdout"

printf 'EBPFOS_KVM_TEST_BUSYBOX_WIRING_PASS workloads=2 fail_closed=1\n'
