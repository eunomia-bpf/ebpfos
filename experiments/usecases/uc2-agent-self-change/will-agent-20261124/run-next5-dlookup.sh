#!/bin/sh
# One fifth-cohort comparison of the sampled dentry lookup root.
# Reach and decision rule: next5-dlookup-plan.json, recorded before production.
# No repeat for host load. No debugger or image build. The original and
# candidate site report is recorded before this workload is submitted.
set -u
T=/workspaces/store/trees/edit-loop-native
exec python3 experiments/usecases/uc1-specialized/application_cases.py \
  --tree "$T" --image native --run 20261126-will-next5-dlookup \
  --switch-package "$T/raw/agent-next5-dlookup-20261126/package" \
  --switch-application build --scope-from-start --load-verified-tiers \
  --build-workload libbpf \
  --build-data-disk "$T/inputs/workloads/compilation/workload-data.ext4" \
  --switch-pairs 5 --switch-diagnostic "$@" switch-run
