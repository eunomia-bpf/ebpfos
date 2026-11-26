#!/bin/sh
# Fourth agent cohort, rerun of cohort A (page_cache_async_ra) in build scope (USECASE, 2026-11-26).
#
# Cohorts 1737/1739 published their rule into /sys/fs/cgroup/case4-database while
# the build ran in sibling case4-build, so the build never ran the candidate
# (run_cnt 0; commit 2b3e527847). VERIFY's fix eb5c14d948 nests the build group
# inside the published one. This rerun asks the same question with the same
# package, rule and five alternating pairs, once. Rule: next4-rerun-plan.json.
set -u
T=/workspaces/store/trees/edit-loop-native
python3 experiments/usecases/uc1-specialized/application_cases.py \
  --tree "$T" --image native --run 20261126-will-next4-ra-async-build \
  --switch-package "$T/raw/agent-next4-page_cache_async_ra-20261126/package" \
  --switch-application build --scope-from-start --load-verified-tiers \
  --build-workload libbpf \
  --build-data-disk "$T/inputs/workloads/compilation/workload-data.ext4" \
  --switch-pairs 5 --switch-diagnostic switch-run
echo "next4-ra-async-build runner rc=$?"
