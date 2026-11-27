#!/bin/sh
# One service cohort; judge its median paired nginx p99 difference and integrity.
# nginx is selected; the concurrent build has the same sibling path in both arms.
set -u
T=/workspaces/store/trees/edit-loop-native
exec python3 experiments/usecases/uc1-specialized/application_cases.py \
  --tree "$T" --image aot \
  --run 20261126-verify-service-tcp-poll-five-pairs \
  --switch-package "$T/raw/verify-service-tcp-poll-20261126/package" \
  --switch-application nginx --scope-from-start --load-verified-tiers \
  --build-cgroup-path /sys/fs/cgroup/case4-build \
  --build-workload libbpf \
  --build-data-disk "$T/inputs/workloads/compilation/workload-data.ext4" \
  --switch-pairs 5 --switch-diagnostic "$@" switch-run
