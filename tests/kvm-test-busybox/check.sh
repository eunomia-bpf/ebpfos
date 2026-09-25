#!/bin/sh
# SPDX-License-Identifier: MIT
# The acceptance gate must run every declared workload through one successor
# stage per workload, each with its own result directory, pinned to the observed
# workload oracle, and must stop at the first stage that fails.  The stage itself
# is the authority on the workload oracle; the gate only sequences it.  A stub
# `make` records the invocations so the sequencing is checked without a real
# multi-hour KVM run.
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
tmp=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-kvm-test-busybox.XXXXXX")
trap 'rm -rf -- "$tmp"' EXIT HUP INT TERM

fixtures="$tmp/workloads.json"
cat >"$fixtures" <<'JSON'
{"artifact_kind":"ebpfos-successor-workload-fixtures","format_version":1,
 "runtime_proof":false,
 "workloads":[{"id":"busybox-echo"},{"id":"busybox-cat-hello"}]}
JSON

stub="$tmp/bin"
mkdir -p "$stub"
cat >"$stub/make" <<'SH'
#!/bin/sh
log=${KVM_TEST_STUB_LOG:?}
workload=
result=
expect=
commit=
build=
role=
for argument in "$@"; do
	case $argument in
		SELFHOST_SUCCESSOR_WORKLOAD_ID=*) workload=${argument#*=} ;;
		SELFHOST_STAGE_RESULT=*) result=${argument#*=} ;;
		SELFHOST_SUCCESSOR_BUILD_ROOT=*) build=${argument#*=} ;;
		SELFHOST_SUCCESSOR_EXPECT_WORKLOAD=*) expect=${argument#*=} ;;
		SELFHOST_SUCCESSOR_COMMIT=*) commit=${argument#*=} ;;
		SELFHOST_SUCCESSOR_ROLE_UNIT_DIR=*) role=${argument#*=} ;;
	esac
done
test "$build" = "${SELFHOST_SUCCESSOR_BUILD_ROOT:-$SELFHOST_KVM_TEST_RUNS/build}/$workload"
# The authenticated role unit must reach the stage on the command line, so the
# gate cannot silently fall back to the interpreter-only runtime.
test "$role" = "$SELFHOST_SUCCESSOR_ROLE_UNIT_DIR"
printf 'workload=%s expect=%s commit=%s role=%s result=%s\n' \
	"$workload" "$expect" "$commit" "$role" "$result" >>"$log"
test "$workload" != busybox-cat-hello || exit "${KVM_TEST_STUB_FAIL:-0}"
SH
chmod +x "$stub/make"

log="$tmp/invocations.log"
run () {
	PATH="$stub:$PATH" \
	KVM_TEST_STUB_LOG="$log" \
	SELFHOST_SUCCESSOR_WORKLOAD_FIXTURES="$fixtures" \
	SELFHOST_KVM_TEST_RUNS="$tmp/runs" \
	"$root/scripts/run-kvm-test-busybox.sh"
}

# Both workloads run, in fixture order, each with its own result directory, and
# the gate pins the observed-oracle mode on the command line.
run >"$tmp/stdout" 2>"$tmp/stderr"
test "$(wc -l <"$log")" -eq 2
grep -q '^workload=busybox-echo expect=1 commit=1 role= result=.*/runs/busybox-echo$' "$log"
grep -q '^workload=busybox-cat-hello expect=1 commit=1 role= result=.*/runs/busybox-cat-hello$' "$log"
grep -q 'EBPFOS_KVM_TEST_BUSYBOX_PASS workloads=2 ' "$tmp/stdout"

# A role unit given to the gate reaches every workload's stage, so the accepted
# chain's independently verified entrypoints are what the gate measures.
unit="$tmp/role-unit"
mkdir -p "$unit"
: >"$log"
SELFHOST_SUCCESSOR_ROLE_UNIT_DIR="$unit" run >"$tmp/stdout" 2>"$tmp/stderr"
test "$(grep -c "^workload=.* role=$unit result=" "$log")" -eq 2

: >"$log"
SELFHOST_SUCCESSOR_BUILD_ROOT="$tmp/external-build" run >"$tmp/stdout" 2>"$tmp/stderr"
test "$(wc -l <"$log")" -eq 2

# An ambient SELFHOST_SUCCESSOR_COMMIT=0 must not demote the run: the command
# line pin wins over the exported default.
: >"$log"
SELFHOST_SUCCESSOR_COMMIT=0 SELFHOST_SUCCESSOR_EXPECT_WORKLOAD=0 run \
	>"$tmp/stdout" 2>"$tmp/stderr"
grep -q 'expect=1 commit=1' "$log"

# A stage failure stops the gate at that workload and never claims a pass.
: >"$log"
set +e
KVM_TEST_STUB_FAIL=1 run >"$tmp/stdout" 2>"$tmp/stderr"
status=$?
set -e
test "$status" -ne 0
test "$(wc -l <"$log")" -eq 2
! grep -q EBPFOS_KVM_TEST_BUSYBOX_PASS "$tmp/stdout"

# An empty or malformed fixture set cannot pass as a workload gate.
: >"$log"
printf '{"artifact_kind":"ebpfos-successor-workload-fixtures","runtime_proof":true,"workloads":[{"id":"busybox-echo"}]}\n' \
	>"$fixtures"
set +e
run >"$tmp/stdout" 2>"$tmp/stderr"
status=$?
set -e
test "$status" -ne 0
test ! -s "$log"
! grep -q EBPFOS_KVM_TEST_BUSYBOX_PASS "$tmp/stdout"

# An id carrying whitespace would word-split into several bogus workloads, and a
# duplicated id would run the same workload twice into one result directory.
# Both are fixture defects, so the gate must refuse without invoking a stage.
for malformed in \
	'[{"id":"busybox echo"}]' \
	'[{"id":"busybox-echo"},{"id":"busybox-echo"}]' \
	'[{"id":""}]'; do
	: >"$log"
	printf '{"artifact_kind":"ebpfos-successor-workload-fixtures","runtime_proof":false,"workloads":%s}\n' \
		"$malformed" >"$fixtures"
	set +e
	run >"$tmp/stdout" 2>"$tmp/stderr"
	status=$?
	set -e
	test "$status" -ne 0
	test ! -s "$log"
	! grep -q EBPFOS_KVM_TEST_BUSYBOX_PASS "$tmp/stdout"
done

printf 'EBPFOS_KVM_TEST_BUSYBOX_WIRING_PASS workloads=2 fail_closed=1 pinned=1\n'
