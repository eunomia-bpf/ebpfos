#!/bin/sh
# LTP fork, exec, stat and socket cases on Native and on AOT with the version published (agreement between arms).
# usage: run-ltp.sh RUN
set -e
cd "$(dirname "$0")/../.."
python3 tools/eval/correctness/ltp.py --tree /workspaces/store/trees/edit-loop-native --out /workspaces/store/trees/edit-loop-native/raw/"$1" --cases /workspaces/store/aotcost/ltp-cases   --timeout 60 --arms native,aot --package /workspaces/store/trees/edit-loop-native/raw/aot-cost-20261201/version/package
