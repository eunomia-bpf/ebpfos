#!/bin/sh
# W2's set without the entry that broke TCP receive (USECASE, 2026-11-25).
#
# The full W2 package WARNs in its compiled tcp_recvmsg_locked on every boot
# (five separate guests) and never reaches CASE_REALTIME_END, so it cannot give
# a task time. This run publishes the same admission set minus that one entry -
# 30 of 31, byte-identical for the rest (w2-derive.py) - and asks the question
# case study 2 actually needs: with the broken receive path gone, does the
# workload finish, and what does the build task cost?
#
# Five pairs, candidate/control alternating exactly as 1647 and 1683 did.
set -u
T=/workspaces/store/trees/edit-loop-native
python3 experiments/usecases/uc1-specialized/application_cases.py \
  --tree "$T" --image native --run 20261125-will-w2-norecvmsg-five \
  --switch-package "$T/raw/w2-no-recvmsg-20261125/package" \
  --switch-application build --scope-from-start --load-verified-tiers \
  --build-workload libbpf \
  --build-data-disk "$T/inputs/workloads/compilation/workload-data.ext4" \
  --switch-pairs 5 --switch-diagnostic switch-run
echo "w2-norecvmsg runner rc=$?"