#!/bin/sh
# VERIFY's second Linux-build set for the fourth agent cohort (case 2),
# 2026-11-26, rerun under one named runner defect.
#
# Defect (fixed in application_cases.py, commit noted in next4-llvm-npm-plan.json):
# the first set published the candidate into /sys/fs/cgroup/case4-database
# while the build controller entered the sibling /sys/fs/cgroup/case4-build.
# The rule keys on the cgroup inode and matches descendants, so the build was
# outside the scope: the candidate's run_cnt was 0 and every "candidate" arm
# measured the same kernel as its control. The first set is kept as
# 20261126-verify-linux-ra-async; this one replaces it as the measurement.
#
# Five-pair schedule unchanged;current operator keep rule:
# Operator correction 2026-11-27 (9b2312e512): keep when the paired
# median difference is better than zero and integrity plus publication/
# restoration checks pass. No agreement or minimum-effect gate.
set -u
T=/workspaces/store/trees/edit-loop-native
python3 experiments/usecases/uc1-specialized/application_cases.py \
  --tree "$T" --image native --run 20261126-verify-linux-ra-async-r2 \
  --switch-package "$T/raw/agent-next4-page_cache_async_ra-20261126/package" \
  --switch-application database --scope-from-start --load-verified-tiers \
  --build-workload linux \
  --build-data-disk "$T/inputs/workloads/compilation/workload-data.ext4" \
  --switch-pairs 5 --switch-diagnostic switch-run
echo "verify-linux-ra-async-r2 rc=$?"
