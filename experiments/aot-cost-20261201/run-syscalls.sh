#!/bin/sh
# Ten alternating Native / AOT+version cycles of syscall-bench (fork, exec, stat, socket, ...), the recorded protocol.
# usage: run-syscalls.sh RUN
set -e
cd "$(dirname "$0")/../.."
python3 tools/eval/workloads/syscalls.py --tree /workspaces/store/trees/edit-loop-native --run "$1" --cpus 0-3 --pin-vcpus --cycles 10 --prepared-tools   --package /workspaces/store/trees/edit-loop-native/raw/aot-cost-20261201/version/package
