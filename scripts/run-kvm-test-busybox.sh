#!/bin/sh
# SPDX-License-Identifier: MIT
# Repository acceptance gate: run every declared successor BusyBox workload in a
# real four-vCPU successor KVM guest, one workload per run, stopping at the first
# failure.  Each stage run already fails closed unless the guest produced the
# observed workload oracle for that workload, so a proxy or diagnostic-only
# result cannot pass, and the declared fixtures decide which workloads exist.
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
FIXTURES=${SELFHOST_SUCCESSOR_WORKLOAD_FIXTURES:-$ROOT/tests/target-immutable-ramfs/fixtures/workloads.json}
RUNS=${SELFHOST_KVM_TEST_RUNS:-$ROOT/results/kvm-test-busybox-$(date -u +%Y%m%dT%H%M%SZ)}

test -s "$FIXTURES"
workloads=$(python3 -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8"))
assert value.get("artifact_kind") == "ebpfos-successor-workload-fixtures"
assert value.get("runtime_proof") is False
print(" ".join(item["id"] for item in value["workloads"]))
' "$FIXTURES")
test -n "$workloads"

count=0
for workload in $workloads; do
	result="$RUNS/$workload"
	# Pinning the observed-workload mode on the command line keeps an ambient
	# environment from demoting the run to publication-only evidence.
	make -s -C "$ROOT" selfhost-successor-stage-kvm \
		SELFHOST_SUCCESSOR_WORKLOAD_ID="$workload" \
		SELFHOST_SUCCESSOR_EXPECT_WORKLOAD=1 SELFHOST_SUCCESSOR_COMMIT=1 \
		SELFHOST_STAGE_RESULT="$result"
	python3 -c '
import json, os, sys
path, workload = sys.argv[1], sys.argv[2]
if not os.path.isfile(path):
    raise SystemExit("stage produced no workload oracle: " + path)
value = json.load(open(path, encoding="utf-8"))
assert value.get("artifact_kind") == "ebpfos-successor-workload-kvm-oracle"
assert value.get("workload_id") == workload, value.get("workload_id")
assert value.get("business_oracle") == "PASS", value.get("business_oracle")
' "$result/workload-oracle.json" "$workload"
	count=$((count + 1))
done
printf 'EBPFOS_KVM_TEST_BUSYBOX_PASS workloads=%s results=%s\n' "$count" "$RUNS"
