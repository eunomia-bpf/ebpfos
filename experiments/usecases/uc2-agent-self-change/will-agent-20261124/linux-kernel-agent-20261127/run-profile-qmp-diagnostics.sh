#!/bin/sh
set -u
T=/workspaces/store/trees/edit-loop-native
exec python3 experiments/usecases/uc1-specialized/application_cases.py \
 --tree "$T" --image native --run 20261127-verify-linux-kernel-agent-profile-qmp-diagnostics \
 --switch-application build --scope-from-start --load-verified-tiers \
 --build-cgroup-path /sys/fs/cgroup/case4-build/case4-build \
 --build-workload linux-kernel \
 --build-data-disk /workspaces/store/linux-build-workload-20261127/workload-data.ext4 \
 --profile-kernel --duration 3600 --switch-diagnostic "$@" switch-run
