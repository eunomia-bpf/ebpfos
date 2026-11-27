#!/bin/sh
# One five-pair cohort for the new grouped qword-store C version, RQ7/RQ5.
set -u
T=/workspaces/store/trees/edit-loop-native
exec python3 experiments/usecases/uc1-specialized/application_cases.py \
 --tree "$T" --image native --run 20261127-verify-linux-agent-zero-word8-five-pairs \
 --switch-package "$T/raw/agent-linux-page-zero-word8-20261127/package" \
 --switch-application build --scope-from-start --load-verified-tiers \
 --build-cgroup-path /sys/fs/cgroup/case4-build/case4-build \
 --build-workload linux-kernel \
 --build-data-disk /workspaces/store/linux-build-workload-20261127/workload-data.ext4 \
 --switch-pairs 5 --switch-diagnostic "$@" switch-run
