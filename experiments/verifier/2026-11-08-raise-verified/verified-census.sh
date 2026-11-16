#!/bin/sh
# Submit the isolation census VERIFIED publishes from, with its settings stated
# here rather than inherited: the tree's own CENSUS_* defaults are KOPS's
# control settings (4,096 MiB, one load per guest, a 1 CPU-second load budget)
# and a census cannot inherit them without silently changing what a verdict
# means. A load stopped at 1 CPU-second reports budget_exceeded, and the
# 2026-11-15 census measured a *verified* load's own verification at up to
# 22.0 s CPU (p99 0.08 s over 23,002 loads), so at 1 s real verifications
# leave the verified count.
# Four loads in a 6,144 MiB guest is a setting, not an inherited default: the
# 10,819 of 2026-11-15 ran at 4,096 MiB, --load-jobs 0 (which export_workers
# caps to 2) and no CPU budget, so that count is a 4096/2 number and this
# census differs from it in workers and budget as well as base.
#
# usage: verified-census.sh REV CENSUS_DIR [extra make variables...]
set -eu
shared=/workspaces/repository
tree=/workspaces/store/trees/edit-loop-native
rev=$1 census=$2
shift 2
exec python3 -m tools.jobs submit --kvm --lane VERIFIED --memory-gib 20 -- \
  env RUNG=04-isolation REV="$rev" JOBS=16 \
  CENSUS_DIR="$census" \
  CENSUS_MEMORY_MIB=6144 CENSUS_LOAD_JOBS=4 CENSUS_LOAD_CPU_SECONDS=60 \
  CENSUS_VERIFIER_INPUTS="$tree/build/kernel/bpf/verifier.o $tree/build/kernel/bpf/core.o" \
  sh "$shared/experiments/edit-loop/pipeline_run.sh" "$tree" \
  "$tree/raw/steps-verified-census-$(basename "$census")" verified-census