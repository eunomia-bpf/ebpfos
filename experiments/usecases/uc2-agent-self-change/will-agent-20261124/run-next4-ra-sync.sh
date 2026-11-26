#!/bin/sh
# Fourth agent cohort, cohort B: the cold-stream initial window (USECASE, 2026-11-26).
#
# Same shape and same keep rule as cohort A (next4-cohort-plan.json, stated
# before any run). Runs after cohort A is decided, because both versions bind
# the same source file family and one guest window carries one package.
set -u
T=/workspaces/store/trees/edit-loop-native
python3 experiments/usecases/uc1-specialized/application_cases.py \
  --tree "$T" --image native --run 20261126-will-next4-ra-sync \
  --switch-package "$T/raw/agent-next4-page_cache_sync_ra-20261126/package" \
  --switch-application database --scope-from-start --load-verified-tiers \
  --build-workload libbpf \
  --build-data-disk "$T/inputs/workloads/compilation/workload-data.ext4" \
  --switch-pairs 5 --switch-diagnostic switch-run
echo "next4-ra-sync runner rc=$?"