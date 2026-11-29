#!/bin/sh
set -eu
T=/workspaces/store/trees/edit-loop-native
exec python3 experiments/usecases/uc1-specialized/application_cases.py \
 --tree "$T" --image native --run 20261129-usecase-anon-map-populate-five-pairs \
 --switch-package "$T/raw/agent-anon-map-populate-20261129/package" \
 --switch-application build --scope-from-start \
 --build-cgroup-path /sys/fs/cgroup/case4-build/case4-build \
 --build-workload linux-kernel \
 --build-data-disk /workspaces/store/linux-build-workload-20261127/workload-data.ext4 \
 --switch-pairs 5 --switch-diagnostic "$@" switch-run
