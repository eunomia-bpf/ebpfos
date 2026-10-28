#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
work=${1:?output directory}
mkdir -p "$work"
clang++ -O2 -I"$root/kernel/tools/lib" \
  "$root/tools/componentizer/btf/btf_model.cpp" "$root/tools/componentizer/btf/btf_versions.cpp" \
  $(llvm-config --cxxflags --ldflags --libs support) -std=c++17 \
  -l:libbpf.so.1 -lelf -lz -o "$work/btf-versions"
clang++ -O2 -I"$root/kernel/tools/lib" \
  "$root/tools/componentizer/btf/btf_model.cpp" "$root/tools/componentizer/btf/field_ownership.cpp" \
  $(llvm-config --cxxflags --ldflags --libs support) -std=c++17 \
  -l:libbpf.so.1 -lelf -lz -o "$work/field-ownership"
