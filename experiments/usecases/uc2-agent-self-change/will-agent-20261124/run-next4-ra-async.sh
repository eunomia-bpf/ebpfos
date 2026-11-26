#!/bin/sh
# Fourth agent cohort, cohort A: the readahead window ramp (USECASE, 2026-11-26).
#
# One component, one guest boot per arm, five alternating pairs, same frozen
# Native image and the same libbpf build workload case 2 already uses. The keep
# rule was written before any run in next4-cohort-plan.json:
#   integrities 0, candidate publishes and restores with publication_error 0,
#   candidate faster in 5 of 5 pairs, and median gain >= 0.5 % of the control
#   median. One run: this script is executed once, never repeated.
#
# The loader is placed in case4-database, not case4-build: with --scope-from-start
# the loader's own child releases clients-go, and the build controller waits for
# that file inside case4-build, so a loader inside case4-build deadlocks with it
# (2026-11-25, run-w2-norecvmsg-five.sh).
set -u
T=/workspaces/store/trees/edit-loop-native
python3 experiments/usecases/uc1-specialized/application_cases.py \
  --tree "$T" --image native --run 20261126-will-next4-ra-async \
  --switch-package "$T/raw/agent-next4-page_cache_async_ra-20261126/package" \
  --switch-application database --scope-from-start --load-verified-tiers \
  --build-workload libbpf \
  --build-data-disk "$T/inputs/workloads/compilation/workload-data.ext4" \
  --switch-pairs 5 --switch-diagnostic switch-run
echo "next4-ra-async runner rc=$?"