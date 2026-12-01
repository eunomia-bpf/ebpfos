#!/bin/sh
# Step 1 of the AOT cost task: nginx on Native and on the restored 04-isolation AOT image,
# two alternating pairs, host-side RIP sampling of every vCPU (--sample), existing driver.
set -e
cd "$(dirname "$0")/../.."
python3 tools/eval/workloads/applications.py \
  --tree /workspaces/store/trees/edit-loop-native \
  --run 20261201-aotcost-nginx-sample \
  --applications /workspaces/store/apps/static \
  --apps nginx --pairs 2 --warmup 5 --duration 30 \
  --cpus 0-3 --pin-vcpus --sample --interval 0.1 \
  --wait-for /workspaces/store/trees/edit-loop-native/raw/04-isolation-inputs-restored.marker
