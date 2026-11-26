#!/bin/sh
# One corrected A/B cohort under duplicate-publication and post-build client-wait
# defects; hardware build entry is recorded in postbuild-client-wait-20261126.
# Both variants use the same build cgroup and the existing single publisher.
# Five alternating pairs and the original keep rule; registered zero is not
# an absence test. No package rebuild, new benchmark setting or trusted fallback.
set -u
T=/workspaces/store/trees/edit-loop-native
exec python3 experiments/usecases/uc1-specialized/application_cases.py \
  --tree "$T" --image native --run 20261126-will-next4-ra-async-build-r2 \
  --switch-package "$T/raw/agent-next4-page_cache_async_ra-20261126/package" \
  --switch-application build --scope-from-start --load-verified-tiers \
  --build-cgroup-path /sys/fs/cgroup/case4-build/case4-build \
  --build-workload libbpf \
  --build-data-disk "$T/inputs/workloads/compilation/workload-data.ext4" \
  --switch-pairs 5 --switch-diagnostic "$@" switch-run
