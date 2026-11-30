#!/bin/sh
# VERIFY workload set for the fourth agent cohort (case 2), 2026-11-26.
#
# One cohort of the readahead window-ramp version against the Linux tools
# build, control and candidate in adjacent boots, five pairs. The keep rule is
# the application runner's, quoted unchanged in next4-llvm-npm-plan.json: integrity all 0,
# the candidate publishes with linked == restored and publication_error 0, the
# Operator correction 2026-11-27 (9b2312e512): keep when the paired
# median difference is better than zero and integrity plus publication/
# restoration checks pass. No agreement or minimum-effect gate.
# to repeat.
#
# The packages are the application runner's, used unchanged. The loader stays in
# case4-database for the reason recorded in run-next4-ra-async.sh: with
# --scope-from-start its own child releases clients-go and a loader inside
# case4-build deadlocks with the build controller.
set -u
T=/workspaces/store/trees/edit-loop-native
python3 tools/eval/workloads/application_cases.py \
  --tree "$T" --image native --run 20261126-verify-linux-ra-async \
  --switch-package "$T/raw/agent-next4-page_cache_async_ra-20261126/package" \
  --switch-application database --scope-from-start --load-verified-tiers \
  --build-workload linux \
  --build-data-disk "$T/inputs/workloads/compilation/workload-data.ext4" \
  --switch-pairs 5 --switch-diagnostic switch-run
echo "verify-linux-ra-async rc=$?"
