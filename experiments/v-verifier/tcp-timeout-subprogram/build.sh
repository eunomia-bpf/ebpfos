#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
tree=$1
out=$2
mkdir "$out"
bin=$PWD/.build/toolchain/llvm-bpf/bin
native=$tree/inputs/native.vmlinux
prepared=$tree/inputs/prepared
here=$(dirname "$0")
for group in rate readers; do
    dest=$out/$group
    mkdir "$dest"
    python3 - "$prepared" "$here/$group.json" > "$dest/entries" <<'PY'
import json
from pathlib import Path
import sys
prepared, config = map(Path, sys.argv[1:])
providers = json.loads((prepared / 'source-providers.json').read_text())['units']
for name in json.loads(config.read_text())['entry_points']:
    print(providers[name][0], name)
PY
    inputs=()
    while read -r unit name; do
        "$bin/census-unit" --type-btf "$native" "$prepared/$unit/load.bc" "$name" "$dest/$unit.bc"
        EBPFOS_TYPE_BTF="$native" opt-18 -load-pass-plugin="$bin/btf-types.so" \
            -passes=ebpfos-btf-native-object-descriptions,verify "$dest/$unit.bc" -o "$dest/$name.bc"
        llvm-dis-18 "$dest/$name.bc" -o - | grep '^@__wk_license =' > "$dest/$name.license"
        inputs+=("$name")
        pool=$unit
    done < "$dest/entries"
    test "${#inputs[@]}" = 2
    cmp "$dest/${inputs[0]}.license" "$dest/${inputs[1]}.license"
    llvm-link-18 "$dest/${inputs[0]}.bc" --override="$dest/${inputs[1]}.bc" -o "$dest/join.bc"
    "$bin/census-unit" --bindings "$dest/join.bc" "${inputs[0]}" "$dest/names.tsv"
    LC_ALL=C sort -u "$dest/names.tsv" | "$tree/compiler/koperation-ids" "$native" > "$dest/ids.csv"
    "$bin/bpf-codegen" -mtriple=bpf -mcpu=v4 -filetype=obj -stack-size-section \
        --koperation-bindings="$dest/ids.csv" --aot-pool-namespace="$pool" --source-invariants \
        "$dest/join.bc" -o "$dest/version.o"
    llvm-objdump-18 -drh "$dest/version.o" > "$dest/body.asm"
done
