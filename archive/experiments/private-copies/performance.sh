#!/bin/sh
# The Native/compiled performance baseline of a tree's current images: the
# function check tools/aot/test_rung.py::test_native_aot_performance_baseline
# with experiments/aot/liveaot/current-rungs/phobos.json (six E1 workloads,
# five alternating boot pairs), then its extract into RAW/summary.
# usage: performance.sh RAW   (queue: tools.jobs submit --kvm)
set -eu
mkdir -p "$1"
raw=$(realpath "$1")
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
config=$PWD/experiments/aot/liveaot/current-rungs/phobos.json
printf '{"tools/aot": ["--config", "%s"]}\n' "$config" > "$raw/guest-config.json"
python3 -m pytest -q --guest --guest-config "$raw/guest-config.json" --guest-results "$raw" \
  -p no:cacheprovider tools/aot/test_rung.py::test_native_aot_performance_baseline
python3 experiments/usecases/uc1-specialized/codegen/e1-support/analyse.py --config "$config" \
  --raw "$raw/aot/performance" --out "$raw/summary" --prefix current-
