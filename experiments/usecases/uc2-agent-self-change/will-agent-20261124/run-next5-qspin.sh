#!/bin/sh
# One cohort only; next5-qspin-plan.json states reach, risks and decision rule.
# Submit only after the separately recorded ordinary/site replay is available.
# No debugger, private image, workload change or repeat for host contention.
set -u
T=/workspaces/store/trees/edit-loop-native
exec python3 experiments/usecases/uc1-specialized/application_cases.py \
  --tree "$T" --image native --run 20261126-will-next5-qspin \
  --switch-package "$T/raw/agent-next5-qspin-20261126/package" \
  --switch-application build --scope-from-start --load-verified-tiers \
  --build-workload libbpf \
  --build-data-disk "$T/inputs/workloads/compilation/workload-data.ext4" \
  --switch-pairs 5 --switch-diagnostic "$@" switch-run
