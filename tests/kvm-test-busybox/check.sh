#!/bin/sh
# SPDX-License-Identifier: MIT
# The acceptance gate must run every declared workload through one successor
# stage per workload, each with its own result directory, pinned to the observed
# workload oracle, and must stop at the first stage that fails or that stops
# producing a business-pass oracle.  A stub `make` records the invocations so the
# sequencing is checked without a real multi-hour KVM run.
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
expect=
commit=
for argument in "$@"; do
	case $argument in
		SELFHOST_SUCCESSOR_WORKLOAD_ID=*) workload=${argument#*=} ;;
		SELFHOST_STAGE_RESULT=*) result=${argument#*=} ;;
		SELFHOST_SUCCESSOR_EXPECT_WORKLOAD=*) expect=${argument#*=} ;;
		SELFHOST_SUCCESSOR_COMMIT=*) commit=${argument#*=} ;;
	esac
done
printf 'workload=%s expect=%s commit=%s result=%s\n' \
	"$workload" "$expect" "$commit" "$result" >>"$log"
fail=${KVM_TEST_STUB_FAIL:-0}
if [ "$workload" = busybox-cat-hello ] && [ "$fail" -ne 0 ]; then
	exit "$fail"
fi
# The stage is expected to leave the observed workload oracle behind; emit the
# requested oracle shape minus any injected defect.
mkdir -p "$result"
python3 -c '
import json, sys
result, workload = sys.argv[1], sys.argv[2]
oracle = {"artifact_kind": "ebpfos-successor-workload-kvm-oracle",
          "format_version": 1, "business_oracle": "PASS",
          "workload_id": workload}
defect = sys.argv[3]
if defect == "absent":
    raise SystemExit(0)
if defect == "kind":
    oracle["artifact_kind"] = "ebpfos-successor-publication-kvm-oracle"
if defect == "id":
    oracle["workload_id"] = "wrong-workload"
if defect == "business":
    oracle["business_oracle"] = "NOT_EXECUTED"
with open(result + "/workload-oracle.json", "w", encoding="utf-8") as handle:
    json.dump(oracle, handle)
' "$result" "$workload" "${KVM_TEST_STUB_DEFECT:-}" || exit $?
SH
chmod +x "$stub/make"

log="$tmp/invocations.log"
run () {
	PATH="$stub:$PATH" KVM_TEST_STUB_LOG="$log" \
		SELFHOST_SUCCESSOR_WORKLOAD_FIXTURES="$fixtures" \
		SELFHOST_KVM_TEST_RUNS="$tmp/runs" \
		"$root/scripts/run-kvm-test-busybox.sh"
}

# Both workloads run, in fixture order, each with its own result directory, and
# the gate pins the observed-oracle mode on the command line.
run >"$tmp/stdout" 2>"$tmp/stderr"
test "$(wc -l <"$log")" -eq 2
grep -q '^workload=busybox-echo expect=1 commit=1 result=.*/runs/busybox-echo$' "$log"
grep -q '^workload=busybox-cat-hello expect=1 commit=1 result=.*/runs/busybox-cat-hello$' "$log"
grep -q 'EBPFOS_KVM_TEST_BUSYBOX_PASS workloads=2 ' "$tmp/stdout"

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

# A stage that "succeeds" without a real business-pass oracle still fails the
# gate: absent, wrong-kind, wrong-id, and non-PASS oracles are all rejected.
for defect in absent kind id business; do
	: >"$log"
	rm -rf "$tmp/runs"
	set +e
	KVM_TEST_STUB_DEFECT="$defect" run >"$tmp/stdout" 2>"$tmp/stderr"
	status=$?
	set -e
	test "$status" -ne 0 || { echo "defect $defect was accepted" >&2; exit 1; }
	! grep -q EBPFOS_KVM_TEST_BUSYBOX_PASS "$tmp/stdout"
done

printf 'EBPFOS_KVM_TEST_BUSYBOX_WIRING_PASS workloads=2 fail_closed=1 pinned=1\n'
