#!/bin/sh
# Coordinator10:22/10:24: retry1773 once after the named silent-client defect.
# Unchanged admitted ID-map object; actual entry witness1786 is complete.
# Same five alternating pairs, scope, load and keep rule; host load recorded.
set -u
T=/workspaces/store/trees/edit-loop-native
exec python3 experiments/usecases/uc1-specialized/application_cases.py \
  --tree "$T" --image native --run 20261126-will-next5-idmap-inline-r3 \
  --switch-package "$T/raw/agent-next5-idmap-inline-20261126/package" \
  --switch-application build --scope-from-start --load-verified-tiers \
  --build-cgroup-path /sys/fs/cgroup/case4-build/case4-build \
  --build-workload libbpf \
  --build-data-disk "$T/inputs/workloads/compilation/workload-data.ext4" \
  --switch-pairs 5 --switch-diagnostic "$@" switch-run
