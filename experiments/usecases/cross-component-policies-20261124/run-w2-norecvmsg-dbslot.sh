#!/bin/sh
# W2's no-recvmsg set, published into the database cgroup (USECASE, 2026-11-25).
#
# This is the control for the stall: `run-w2-norecvmsg-five.sh` is byte-identical
# except for one argument, `--switch-application build`, which places the loader
# in /sys/fs/cgroup/case4-build - the cgroup the build controller enters before
# it waits for /output/clients-go. The loader's own child releases clients-go
# (application_cases.py:1481), so with the loader inside case4-build the child
# and the controller wait on each other.
#
# Same package, same image, same five pairs, same runner calls; only the cgroup
# the loader is placed in changes. If the four stalled guests were stalled by
# that cycle, these four finish.
set -u
T=/workspaces/store/trees/edit-loop-native
python3 experiments/usecases/uc1-specialized/application_cases.py \
  --tree "$T" --image native --run 20261125-will-w2-norecvmsg-dbslot \
  --switch-package "$T/raw/w2-no-recvmsg-20261125/package" \
  --switch-application database --scope-from-start --load-verified-tiers \
  --build-workload libbpf \
  --build-data-disk "$T/inputs/workloads/compilation/workload-data.ext4" \
  --switch-pairs 5 --switch-diagnostic switch-run
echo "w2-norecvmsg-dbslot runner rc=$?"