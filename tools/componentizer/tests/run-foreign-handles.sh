#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
out=${1:?untracked output directory required}
mkdir -p "$out"
out=$(CDPATH='' cd -- "$out" && pwd)
clang++ -fPIC -shared "$root/tools/componentizer/foreign_handle_pass.cpp" \
  -o "$out/foreign.so" \
  $(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs
clang -O0 -g -S -emit-llvm "$root/tools/componentizer/tests/foreign_handles.c" \
  -o "$out/source.ll"
EBPFOS_FOREIGN_CONTRACT="$root/tools/componentizer/tests/foreign_handles.tsv" \
  opt -load-pass-plugin="$out/foreign.so" \
  -passes='ebpfos-foreign-handles,default<O2>,verify' \
  -S "$out/source.ll" -o "$out/lowered.ll" 2>"$out/lower.log"
grep -q 'foreign-handles: lowered 8 sites' "$out/lower.log"
for effect in packet_device packet_bytes device_id packet_consume packet_at packet_meta metadata_tag; do
  grep -q "@$effect(" "$out/lowered.ll"
done
if grep -Eq 'getelementptr.*%struct\.(packet|device)' "$out/lowered.ll"; then
  echo 'native foreign field access remains' >&2
  exit 1
fi
sed '/^field.*packet.*bytes.*read/d' \
  "$root/tools/componentizer/tests/foreign_handles.tsv" > "$out/missing.tsv"
if EBPFOS_FOREIGN_CONTRACT="$out/missing.tsv" \
    opt -load-pass-plugin="$out/foreign.so" -passes=ebpfos-foreign-handles \
    -S "$out/source.ll" -o /dev/null >"$out/reject.log" 2>&1; then
  echo 'missing field rule was accepted' >&2
  exit 1
fi
grep -q 'unmapped field packet.bytes read' "$out/reject.log"
clang -target bpf -mcpu=v4 -O0 -g -S -emit-llvm \
  "$root/tools/componentizer/tests/foreign_handles.c" \
  -o "$out/bpf-source.ll"
EBPFOS_FOREIGN_CONTRACT="$root/tools/componentizer/tests/foreign_handles.tsv" \
  opt -load-pass-plugin="$out/foreign.so" \
  -passes='ebpfos-foreign-handles,verify' \
  "$out/bpf-source.ll" -o "$out/bpf-lowered.bc" 2>"$out/bpf.log"
llc -march=bpf -filetype=obj "$out/bpf-lowered.bc" -o "$out/bpf-lowered.o"
printf 'foreign_handles PASS raw=%s\n' "$out"
