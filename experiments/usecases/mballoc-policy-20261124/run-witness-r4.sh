#!/bin/sh
# Execution witness for r4 (coordinator, 2026-11-25): one untimed boot with r4
# held globally from before the services start, the runner's existing hardware
# JIT entry observation on ext4_mb_normalize_request for the postgres task, the
# pgbench scale-16 load on the flag-marked disk. Question: does r4's body run?
# This is a new, untimed question (the timed arms 1611/1613 stand as run).
set -u
T=/workspaces/store/trees/edit-loop-native
D=/workspaces/repository/experiments/usecases/mballoc-policy-20261124
OUT=$T/raw/mballoc-policy-r4-witness-20261125
mkdir -p "$OUT"
python3 "$D/pg_ext4_arm.py" --arm policy --template $T/raw/mballoc-policy-20261124/pg-flags.ext4 --disk "$OUT/policy.ext4" --pgbench-scale 16 --pgbench-seconds 60 -- \
  --tree "$T" --image native --run 20261125-mballoc-r4-witness --switch-application database --scope-from-start \
  --switch-package $T/raw/mballoc-policy-r4-20261125/package --switch-global --load-verified-tiers \
  --jit-witness --witness-function ext4_mb_normalize_request switch-run > "$OUT/policy.runner.log" 2>&1
echo "policy runner rc=$?" >> "$OUT/status.txt"
python3 "$D/measure.py" --image "$OUT/policy.ext4" --arm policy --out "$OUT/policy-extents" > "$OUT/policy.measure.log" 2>&1
echo "policy measure rc=$?" >> "$OUT/status.txt"
