#!/bin/sh
# Reached ID-map root; distinct inline-search source version, one cohort only.
# Reach, risks and keep rule were recorded in next5-idmap-inline-plan.json.
# Ordinary/site replay precedes execution; no trusted fallback is requested.
# The fixed startup runner publishes once. Both arms use the same build path.
set -u
T=/workspaces/store/trees/edit-loop-native
exec python3 experiments/usecases/uc1-specialized/application_cases.py \
  --tree "$T" --image native --run 20261126-will-next5-idmap-inline \
  --switch-package "$T/raw/agent-next5-idmap-inline-20261126/package" \
  --switch-application build --scope-from-start --load-verified-tiers \
  --build-cgroup-path /sys/fs/cgroup/case4-build/case4-build \
  --build-workload libbpf \
  --build-data-disk "$T/inputs/workloads/compilation/workload-data.ext4" \
  --switch-pairs 5 --switch-diagnostic "$@" switch-run
