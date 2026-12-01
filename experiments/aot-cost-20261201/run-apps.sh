#!/bin/sh
# Alternating Native / AOT+version pairs of one application with the RQ4 protocol (5 s warmup, 30 s).
# usage: run-apps.sh RUN APP PAIRS      (APP: nginx | redis | database)
set -e
cd "$(dirname "$0")/../.."
python3 tools/eval/workloads/applications.py --tree /workspaces/store/trees/edit-loop-native --run "$1" --applications /workspaces/store/apps/static   --apps "$2" --database postgres --pairs "$3" --warmup 5 --duration 30 --redis-requests 1000000 --cpus 0-3 --pin-vcpus   --package /workspaces/store/trees/edit-loop-native/raw/aot-cost-20261201/version/package
