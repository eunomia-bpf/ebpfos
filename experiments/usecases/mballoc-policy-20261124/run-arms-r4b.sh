#!/bin/sh
# r4b (coordinator, 2026-11-25): as run-arms-r4.sh, with the version held from
# before the services start (--scope-from-start), so initdb, the pgbench load
# and the timed run all allocate under it, and a larger pgbench load (scale 16,
# a 60 s timed run) so relation files grow past the 16 MiB policy unit.
set -u
T=/workspaces/store/trees/edit-loop-native
D=/workspaces/repository/experiments/usecases/mballoc-policy-20261124
TEMPLATE=$T/raw/mballoc-policy-20261124/pg-flags.ext4
OUT=$T/raw/mballoc-policy-pg-r4b-20261125
mkdir -p "$OUT"
for arm in ${ARMS:-original policy}; do
  case $arm in
    original) extra='' ;;
    policy) extra="--switch-package $T/raw/mballoc-policy-r4-20261125/package --switch-global --load-verified-tiers" ;;
  esac
  python3 "$D/pg_ext4_arm.py" --arm "$arm" --template "$TEMPLATE" --disk "$OUT/$arm.ext4" --pgbench-scale 16 --pgbench-seconds 60 -- \
    --tree "$T" --image native --run "20261125-mballoc-pg-r4b-$arm" --switch-application database --scope-from-start $extra switch-run \
    > "$OUT/$arm.runner.log" 2>&1
  echo "$arm runner rc=$?" >> "$OUT/status.txt"
  python3 "$D/measure.py" --image "$OUT/$arm.ext4" --arm "$arm" --out "$OUT/$arm-extents" > "$OUT/$arm.measure.log" 2>&1
  echo "$arm measure rc=$?" >> "$OUT/status.txt"
done
