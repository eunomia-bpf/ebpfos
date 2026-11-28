#!/bin/sh
# One five-pair cohort, authorized 2026-11-27. No compilation.
set -u
T=/workspaces/store/trees/edit-loop-native
D=/workspaces/repository/experiments/usecases/mballoc-policy-20261124
cohort=${2:-readyfix-20261127}
OUT=$T/raw/mballoc-r4-pg-cohort-$cohort
RUN_PREFIX=20261127-mballoc-r4-pg-readyfix
[ "$cohort" = readyfix-20261127 ] || RUN_PREFIX=mballoc-r4-pg-$cohort
run_arm() {
 pair=$1
 arm=$2
 extra=
 if [ "$arm" = r4 ]; then
  extra="--switch-package $T/raw/mballoc-policy-r4-20261125/package --switch-global --load-verified-tiers"
 fi
 # 'policy' selects the same marked guest directory for BOTH arms.
 python3 "$D/pg_ext4_arm.py" --arm policy \
  --template "$T/raw/mballoc-policy-20261124/pg-flags.ext4" \
  --disk "$OUT/pair-$pair-$arm.ext4" --pgbench-scale 200 --pgbench-seconds 60 \
  --sequential-scan ${PREPARE_ONLY:+--prepare-only} -- \
  --tree "$T" --image native --run "$RUN_PREFIX-pair-$pair-$arm" \
  --switch-application database --scope-from-start $extra switch-run \
  > "$OUT/pair-$pair-$arm.runner${PREPARE_ONLY:+.prepare}.log" 2>&1
 rc=$?
 echo "pair-$pair-$arm runner $rc" >> "$OUT/status${PREPARE_ONLY:+.prepare}.txt"
 [ "$rc" -eq 0 ] || return "$rc"
 if [ -z "${PREPARE_ONLY:-}" ]; then
  python3 "$D/measure.py" --image "$OUT/pair-$pair-$arm.ext4" --arm policy \
   --out "$OUT/pair-$pair-$arm-extents" > "$OUT/pair-$pair-$arm.measure.log" 2>&1
  rc=$?
  echo "pair-$pair-$arm measure $rc" >> "$OUT/status${PREPARE_ONLY:+.prepare}.txt"
  return "$rc"
 fi
}
main() {
 resume_after=${1:-}
 status=0
 mkdir -p "$OUT"
 for pair in 00 01 02 03 04; do
  case "$pair" in
   00|02|04) arms='original r4';;
   *) arms='r4 original';;
  esac
  for arm in $arms; do
   if [ -n "$resume_after" ]; then
    [ "$pair-$arm" != "$resume_after" ] || resume_after=
    continue
   fi
   run_arm "$pair" "$arm" || status=$?
  done
 done
 return "$status"
}
main "$@"
exit $?
