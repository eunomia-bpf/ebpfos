#!/bin/sh
# Item 21: apply and roll back each update-stream candidate at run time (USECASE).
#
# The 14 `new_runtime_candidate` commits of `raw/update-stream-c642-20261124`
# are packaged by `packages.py` from VERIFY's own bound entries. Each is
# published into the running Native image with nginx, PostgreSQL and Redis
# running, held for the observation window, then withdrawn - once each, a first
# run. Every candidate is its own guest, so one failure does not hide the next.
#
# stage-01 has no bound entry (its 45 components all failed to link with
# `component unit source type mismatch: _raw_spin_lock`), which is itself a
# result: the candidate exists in source but has nothing to load. It is skipped
# here and reported from its `entries.json`.
set -u
T=/workspaces/store/trees/edit-loop-native
P="$T/raw/update-stream-packages-20261125"
DATA="$T/inputs/workloads/compilation/workload-data.ext4"
if [ "${1:-}" = --real-fixes ]; then
  shift
  action=switch-run
  if [ "${1:-}" = --prepare ]; then action=switch-prepare; shift; fi
  P="$T/raw/update-stream-real-fixes-20261126"
  status=0
  for commit in "$@"; do
    python3 experiments/usecases/uc1-specialized/application_cases.py \
      --tree "$T" --image native --run "20261126-will-real-fix-$commit" \
      --switch-package "$P/$commit/package" --switch-application database \
      --load-verified-tiers --build-workload libbpf --build-data-disk "$DATA" \
      --switch-diagnostic \
      --workload-controller experiments/usecases/update-stream-20261124/real-fix-publication.sh \
      --workload-files "$P/real-fix-holder-files.json" --workload-argument "$commit" \
      "$action"
    current=$?
    echo "$commit runner rc=$current"
    if [ "$current" -ne 0 ]; then status=$current; fi
  done
  exit "$status"
fi
for stage in "$@"; do
  case "$stage" in
    stage-01) continue ;;
  esac
  echo "=== $stage"
  python3 experiments/usecases/uc1-specialized/application_cases.py \
    --tree "$T" --image native --run "20261125-will-update-$stage" \
    --switch-package "$P/$stage/package" \
    --switch-application database --scope-from-start --load-verified-tiers \
    --build-workload libbpf --build-data-disk "$DATA" \
    --switch-diagnostic switch-run
  echo "$stage runner rc=$?"
done
