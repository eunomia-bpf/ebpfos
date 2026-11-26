#!/bin/sh
# VERIFY fifth cohort for case 2 (2026-11-26): wake placement.
#
# One cohort of select_task_rq_fair-sync-stay against the libbpf build, control
# and candidate in adjacent boots, five pairs, one run. The keep rule is
# USECASE's, quoted unchanged in next5-sched-plan.json: integrity all 0, the
# candidate publishes with linked == restored and publication_error 0, the
# candidate is faster in 5 of 5 cycles, and the median gain is at least 0.5 %
# of the control median. Host contention is recorded, never a reason to repeat.
#
# Workload: libbpf, not linux. The subsystem was chosen by reach: the retained
# samples of the libbpf build arm (20261124-will-agent-libbpf-profile-r3)
# contain select_task_rq_fair, the linux arm's do not. ext4 mballoc is
# unreachable in either, because the build writes to a tmpfs overlay.
#
# The package is the producer's own,
# raw/agent-next5-select_task_rq_fair-20261126/package, used unchanged. The
# loader publishes into case4-build with --scope-from-start; its control
# child moves to case4-controller, while the build enters the nested
# case4-build/case4-build group. This uses eb5c14d948 without putting the
# database service inside the experimental scheduler scope. The reason for
# --scope-from-start is
# recorded in run-verify-linux-ra-async.sh; the build group is nested inside
# the published group by application_cases.py, so the rule covers the build's
# cgroup.
set -u
T=/workspaces/store/trees/edit-loop-native
exec python3 experiments/usecases/uc1-specialized/application_cases.py \
  --tree "$T" --image native --run 20261126-verify-libbpf-sched-stay \
  --switch-package "$T/raw/agent-next5-select_task_rq_fair-20261126/package" \
  --switch-application build --scope-from-start --load-verified-tiers \
  --build-workload libbpf \
  --build-data-disk "$T/inputs/workloads/compilation/workload-data.ext4" \
  --switch-pairs 5 --switch-diagnostic "$@" switch-run
