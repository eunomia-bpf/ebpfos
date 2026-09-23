#!/bin/sh
# SPDX-License-Identifier: MIT
# The repository acceptance gate runs the declared successor BusyBox workload
# set in a real four-vCPU successor KVM guest, one workload per run, and stops
# on the first run that fails.  The declared fixture is the authority for which
# workloads exist; each stage run supplies its own result directory and already
# fails closed unless the guest produced the observed workload oracle, so a
# nonzero stage status ends the gate before the next workload starts.
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
FIXTURES=${SELFHOST_SUCCESSOR_WORKLOAD_FIXTURES:-$ROOT/tests/target-immutable-ramfs/fixtures/workloads.json}
RUNS=${SELFHOST_KVM_TEST_RUNS:-$ROOT/results/kvm-test-busybox-$(date -u +%Y%m%dT%H%M%SZ)}

test -s "$FIXTURES"
workloads=$(python3 -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8"))
if value.get("artifact_kind") != "ebpfos-successor-workload-fixtures":
    raise SystemExit("invalid successor workload fixtures")
if value.get("runtime_proof") is not False:
    raise SystemExit("successor workload fixtures are not runtime proof inputs")
print(" ".join(item["id"] for item in value["workloads"]))
' "$FIXTURES")
test -n "$workloads"

count=0
for workload in $workloads; do
	make -s -C "$ROOT" selfhost-successor-stage-kvm \
		SELFHOST_SUCCESSOR_WORKLOAD_ID="$workload" \
		SELFHOST_STAGE_RESULT="$RUNS/$workload"
	count=$((count + 1))
done

printf 'EBPFOS_KVM_TEST_BUSYBOX_PASS workloads=%s results=%s\n' \
	"$count" "$RUNS"
