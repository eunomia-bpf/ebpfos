#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
clang++ -std=c++17 -O2 -Wall -Wextra -Werror \
  -isystem "$(llvm-config --includedir)" \
  -I"$root/kernel/tools/include/uapi" -I"$root/kernel/tools/include" \
  -I"$root/kernel/tools/lib" \
  -o "${1:?output binary}" "$root/tools/componentizer/imports/cut_authority.cpp" \
  "$root/tools/ownership/btf_model.cpp" \
  $(llvm-config --cxxflags --ldflags --libs support) -std=c++17 \
  -l:libbpf.so.1 -lelf -lz
