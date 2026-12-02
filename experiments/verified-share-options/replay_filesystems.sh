#!/usr/bin/env bash
# Census 1899 replay with the job 1971 command and its default 16 MiB log.
set -euo pipefail
cd "$(dirname "$0")/../.."
tree=/workspaces/store/trees/edit-loop-native
out="$tree/raw/option-use-filesystems-log15-20261202"
exec python3 -m tools.aot.census_export \
  --verify-only \
  --accepted-census "$tree/raw/verified-census-03-filesystems-20261121T2141Z" \
  --sample-interval 10 \
  --verifier-log-level 15 \
  --files "$tree/raw/options-fs-inputs-20261202/files.json" \
  --constant-pools "$tree/raw/options-fs-inputs-20261202/pools.json" \
  --driver "$tree/inputs/exporter/image_export" \
  --kernel-image "$tree/inputs/native.bzImage" \
  --run "$out/guests" \
  --output "$out" \
  --jobs 12 \
  --memory-mib 6144 \
  --load-jobs 4 \
  --load-cpu-seconds 60 \
  --native "$tree/inputs/native.o" \
  --objtool "$tree/build/tools/objtool/objtool" \
  --config "$tree/kernel.config" \
  --source-config "$tree/kernel.config" \
  --syscall-loader \
  --batch-size 512 \
  "$@"
