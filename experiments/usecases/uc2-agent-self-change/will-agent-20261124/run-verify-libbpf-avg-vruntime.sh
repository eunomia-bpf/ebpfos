#!/bin/sh
# One new ID-mapping candidate, with the decision rule in next5-idmap-plan.json.
# The explicit build path is retained in both variants by switch_pairs.
set -u
T=/workspaces/store/trees/edit-loop-native
exec python3 experiments/usecases/uc1-specialized/application_cases.py \
  --tree "$T" --image native --run 20261126-verify-libbpf-avg-vruntime-nice0-divide \
  --switch-package "$T/raw/agent-next5-avg-vruntime-20261126/package" \
  --switch-application build --scope-from-start --load-verified-tiers \
  --build-cgroup-path /sys/fs/cgroup/case4-build/case4-build \
  --build-workload libbpf \
  --build-data-disk "$T/inputs/workloads/compilation/workload-data.ext4" \
  --switch-pairs 5 --switch-diagnostic "$@" switch-run
