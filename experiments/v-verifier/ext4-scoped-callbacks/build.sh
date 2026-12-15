#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Rebuild the three-reader object from the prepared units for this native image.
set -euo pipefail
tree=$1
out=$2
mkdir "$out"
bin=$PWD/.build/toolchain/llvm-bpf/bin
native=$tree/inputs/native.vmlinux
mapfile -t inputs < <(python3 - "$tree" "$(dirname "$0")" <<'PY'
import json
from pathlib import Path
import sys
tree, here = map(Path, sys.argv[1:])
providers = json.loads((tree / 'inputs/prepared/source-providers.json').read_text())['units']
for name in json.loads((here / 'config.json').read_text())['entry_points']:
    print(providers[name][0], name)
PY
)
modules=()
for entry in "${inputs[@]}"; do
    read -r unit name <<< "$entry"
    "$bin/census-unit" --type-btf "$native" "$tree/inputs/prepared/$unit/load.bc" \
        "$name" "$out/$unit.bc"
    EBPFOS_TYPE_BTF="$native" opt-18 -load-pass-plugin="$bin/btf-types.so" \
        -passes=ebpfos-btf-native-object-descriptions,verify "$out/$unit.bc" -o "$out/$name.bc"
    modules+=("$out/$name.bc")
done
test "${#modules[@]}" = 3
llvm-link-18 "${modules[0]}" --override="${modules[1]}" --override="${modules[2]}" -o "$out/join.bc"
"$bin/census-unit" --bindings "$out/join.bc" ext4_buffer_uptodate "$out/names.tsv"
"$tree/compiler/koperation-ids" "$native" < "$out/names.tsv" > "$out/ids.csv"
"$bin/bpf-codegen" -mtriple=bpf -mcpu=v4 -filetype=obj -stack-size-section \
    --koperation-bindings="$out/ids.csv" --aot-pool-namespace="$unit" --source-invariants \
    "$out/join.bc" -o "$out/version.o"
