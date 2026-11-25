#!/bin/sh
# r4 (inode-flag classes, image without project/quota features). One queue job, one guest at a time: control boot with the original
# ext4_mb_normalize_request, then a boot with r3 published for the whole
# machine. Each boot gets a fresh writable copy of the prepared image; the
# host then reads it read-only.
set -u
T=/workspaces/store/trees/edit-loop-native
D=/workspaces/repository/experiments/usecases/mballoc-policy-20261124
TEMPLATE=$T/raw/mballoc-policy-20261124/pg-flags.ext4
OUT=$T/raw/mballoc-policy-pg-r4-20261125
mkdir -p "$OUT"
for arm in ${ARMS:-original policy}; do
  case $arm in
    original) extra='' ;;
    policy) extra="--switch-package $T/raw/mballoc-policy-r4-20261125/package --switch-global --load-verified-tiers" ;;
  esac
  python3 "$D/pg_ext4_arm.py" --arm "$arm" --template "$TEMPLATE" --disk "$OUT/$arm.ext4" -- \
    --tree "$T" --image native --run "20261125-mballoc-pg-r4-$arm" --switch-application database $extra switch-run \
    > "$OUT/$arm.runner.log" 2>&1
  echo "$arm runner rc=$?" >> "$OUT/status.txt"
  python3 "$D/measure.py" --image "$OUT/$arm.ext4" --arm "$arm" --out "$OUT/$arm-extents" > "$OUT/$arm.measure.log" 2>&1
  echo "$arm measure rc=$?" >> "$OUT/status.txt"
done
