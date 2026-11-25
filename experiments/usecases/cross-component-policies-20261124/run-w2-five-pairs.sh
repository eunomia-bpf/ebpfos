#!/bin/sh
# W2's timed arm, run without --build-lease-ms (USECASE, 2026-11-25).
#
# The lease arm (job 1654) hung on the lease path: the adapter that must
# populate task_struct's added fields needs CONFIG_LINK_MIGRATION, which the
# frozen kernel configuration does not define, so nothing allocates a payload
# and the build never finishes. That is an image change, outside the freeze.
#
# This run therefore measures PUBLICATION of the 11 admitted W2 entries on the
# live build workload - the task-time question case study 2 asks - and says so:
# it carries no lease, so it does not test the request-deadline policy itself.
# Same shape as job 1647's five pairs (which finished with a package and no
# --build-lease-ms), with the W2 package in place of free_to_pcs.
set -u
T=/workspaces/store/trees/edit-loop-native
python3 experiments/usecases/uc1-specialized/application_cases.py \
  --tree "$T" --image native --run 20261125-will-w2-publish-five \
  --switch-package "$T/raw/w2-package-20261125/package" \
  --switch-application build --scope-from-start --load-verified-tiers \
  --build-workload libbpf \
  --build-data-disk "$T/inputs/workloads/compilation/workload-data.ext4" \
  --switch-pairs 5 --switch-diagnostic switch-run
echo "w2-publish runner rc=$?"
