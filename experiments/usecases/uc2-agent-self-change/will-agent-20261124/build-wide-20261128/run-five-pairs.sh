#!/bin/sh
# The predeclared five-pair build memory-path cohort.
set -eu
T=/workspaces/store/trees/edit-loop-native
exec python3 experiments/usecases/uc1-specialized/application_cases.py \
 --tree "$T" --image native --run 20261128-usecase-build-cold-read-populate-five-pairs \
 --switch-package "$T/raw/agent-build-cold-read-populate-20261128/package" \
 --switch-application build --scope-from-start \
 --build-cgroup-path /sys/fs/cgroup/case4-build/case4-build \
 --build-workload linux-kernel \
 --build-data-disk /workspaces/store/linux-build-workload-20261127/workload-data.ext4 \
 --switch-pairs 5 --switch-diagnostic "$@" switch-run
