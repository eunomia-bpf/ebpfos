#!/bin/sh
# r4 rerun after the named runner defects (USECASE, 2026-11-25).
#
# Operator: "跑完一遍不允许跑第二遍, 除非我同意或者有 bug" - this is the one
# permitted rerun, and it names the bugs it fixes:
#   1. --scope-from-start ran case4-hold.sh only with a build disk, so under
#      --switch-global the clients were never released (no clients-started
#      snapshot, every client inactive at midrun, window rejected). Fixed in
#      9279668fdb.
#   2. The JIT arming for ext4_mb_normalize_request lived in that same
#      unexecuted hold, so witness.json was empty. Same fix, same file.
# Defect 3 was retired as named: r4 loads trusted because the verified proof
# is rejected (R12 ptr_inode invalid negative access, off=-144), which the
# witness receipt records as verified_error -13 (cbfff15bda).
#
# Question: with the clients actually running under the published version,
# does r4's body run, do relation files extend while it is live, and how do
# the extent counts and pgbench throughput compare with the original arm?
#
# One boot per arm on a fresh sparse copy of the marked image; the runner's
# existing pgbench scale-16 load inserts into pgbench_history throughout the
# 60 s window, so relation files extend while the version is published.
set -u
T=/workspaces/store/trees/edit-loop-native
D=/workspaces/repository/experiments/usecases/mballoc-policy-20261124
TEMPLATE=$T/raw/mballoc-policy-20261124/pg-flags.ext4
OUT=$T/raw/mballoc-policy-r4-fixed-20261125
mkdir -p "$OUT"
for arm in ${ARMS:-original policy}; do
  case $arm in
    original) extra='' ;;
    policy) extra="--switch-package $T/raw/mballoc-policy-r4-20261125/package --switch-global --load-verified-tiers --jit-witness --witness-function ext4_mb_normalize_request" ;;
  esac
  python3 "$D/pg_ext4_arm.py" --arm "$arm" --template "$TEMPLATE" --disk "$OUT/$arm.ext4" --pgbench-scale 16 --pgbench-seconds 60 -- \
    --tree "$T" --image native --run "20261125-mballoc-r4-fixed-$arm" --switch-application database --scope-from-start $extra switch-run \
    > "$OUT/$arm.runner.log" 2>&1
  echo "$arm runner rc=$?" >> "$OUT/status.txt"
  python3 "$D/measure.py" --image "$OUT/$arm.ext4" --arm "$arm" --out "$OUT/$arm-extents" > "$OUT/$arm.measure.log" 2>&1
  echo "$arm measure rc=$?" >> "$OUT/status.txt"
done