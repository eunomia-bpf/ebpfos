#!/bin/sh
# SPDX-License-Identifier: MIT
# Repository acceptance gate: run every declared successor BusyBox workload in a
# real four-vCPU successor KVM guest, one workload per run, stopping at the first
# failure.  The declared fixtures decide which workloads exist, and each stage
# run already fails closed unless the guest produced that workload's observed
# oracle, so proxy or diagnostic-only evidence cannot reach the pass token.
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
FIXTURES=${SELFHOST_SUCCESSOR_WORKLOAD_FIXTURES:-$ROOT/tests/target-immutable-ramfs/fixtures/workloads.json}
RUNS=${SELFHOST_KVM_TEST_RUNS:-$ROOT/results/kvm-test-busybox-$(date -u +%Y%m%dT%H%M%SZ)}
BUILD_ROOT=${SELFHOST_SUCCESSOR_BUILD_ROOT:-$RUNS/build}
# The accepted chain is the independently verified one: the authenticated role
# unit supplies the upstream compiler's resolution of every entrypoint.  Without
# it the runtime is the successor interpreter alone and the stage refuses it.
# Pin whatever unit this run was given onto every workload's command line so an
# ambient value cannot vary between workloads in one gate run.
ROLE_UNIT_DIR=${SELFHOST_SUCCESSOR_ROLE_UNIT_DIR:-}

test -s "$FIXTURES"
# Each id becomes a result path and a Make variable, so an id carrying
# whitespace would split into several bogus workloads and a duplicated id would
# run the same workload twice into the same result directory.  Reject both here,
# where the fixture is still the only thing being trusted, and emit one id per
# line so no read below depends on their not containing spaces.
workloads=$(python3 -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8"))
assert value.get("artifact_kind") == "ebpfos-successor-workload-fixtures"
assert value.get("runtime_proof") is False
ids = [item["id"] for item in value["workloads"]]
for workload in ids:
    assert isinstance(workload, str) and workload
    assert not any(character.isspace() for character in workload)
    assert not workload.startswith("-")
assert len(set(ids)) == len(ids)
sys.stdout.write("".join(f"{workload}\n" for workload in ids))
' "$FIXTURES")
test -n "$workloads"

count=0
for workload in $workloads; do
	# Pinning the observed-workload mode on the command line keeps an ambient
	# environment from demoting the run to publication-only evidence.
	make -s -C "$ROOT" selfhost-successor-stage-kvm \
		SELFHOST_SUCCESSOR_WORKLOAD_ID="$workload" \
		SELFHOST_SUCCESSOR_EXPECT_WORKLOAD=1 SELFHOST_SUCCESSOR_COMMIT=1 \
		SELFHOST_SUCCESSOR_BUILD_ROOT="$BUILD_ROOT/$workload" \
		SELFHOST_SUCCESSOR_ROLE_UNIT_DIR="$ROLE_UNIT_DIR" \
		SELFHOST_STAGE_RESULT="$RUNS/$workload"
	count=$((count + 1))
done
printf 'EBPFOS_KVM_TEST_BUSYBOX_PASS workloads=%s results=%s\n' "$count" "$RUNS"
