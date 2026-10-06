#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
out=${1:?output directory}
mkdir -p "$out"
clang++ $(llvm-config --cxxflags) -std=c++17 -O2 -fPIC -shared \
  -I"$root/kernel/tools/include/uapi" -I"$root/kernel/tools/include" \
  -I"$root/kernel/tools/lib" "$root/tools/componentizer/imports/spin_regions.cpp" \
  -o "$out/spin_regions.so" -l:libbpf.so.1 -lelf -lz
