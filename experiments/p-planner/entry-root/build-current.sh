#!/bin/sh
# Reproduce the first map-root diagnostic against the saved current-image IR.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
out=${1:-"$root/results/p-entry-root-20261002"}
mkdir -p "$out"
out=$(CDPATH='' cd -- "$out" && pwd)
clang++-18 -fPIC -shared -O2 -o "$out/pass.so" \
  "$root/tools/componentizer/plan/entry_root/pass.cpp" \
  $(llvm-config-18 --cxxflags --ldflags --libs core passes transformutils) -Wl,-z,defs
clang-18 -target bpf -O2 -g -fshort-wchar -DP_ROOT_BYTES=4 -emit-llvm \
  -c "$root/tools/componentizer/plan/entry_root/map.c" -o "$out/map.bc"
llvm-link-18 "$root/results/p-funcinfo-current-20261002/aligned.bc" \
  "$out/map.bc" -o "$out/linked.bc"
P_ROOT_TARGET=xfrm_policy_lookup_inexact_addr P_ROOT_ARG_INDEX=1 \
  opt-18 -load-pass-plugin="$out/pass.so" -passes=p-entry-root,verify \
  "$out/linked.bc" -o "$out/root.bc"
llc-18 -mtriple=bpf -mcpu=v3 -filetype=obj "$out/root.bc" -o "$out/root.o"
llvm-objdump-18 -dr "$out/root.o" > "$out/root.disasm"
