#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
clang++-18 -O2 "$root/tools/componentizer/idioms/field_write_table.cpp" \
  $(llvm-config-18 --cxxflags --ldflags --system-libs --libs core irreader analysis) \
  -std=c++17 -I "$root/kernel/tools/lib" -I "$root/kernel/tools/include" \
  "${2:?libbpf static archive required}" -lelf -lz -lzstd -o "${1:?output required}"
