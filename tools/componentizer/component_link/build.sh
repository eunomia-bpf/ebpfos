#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
clang++ -I"$root/kernel/tools/lib" "$root/tools/componentizer/component_link/link.cpp" \
  "$root/tools/ownership/btf_model.cpp" -o "${1:?output required}" \
  $(llvm-config --cxxflags --ldflags --libs core irreader bitwriter transformutils ipo linker passes) \
  -Wall -Wextra -Wno-unused-parameter -Wl,-z,defs -l:libbpf.so.1 -lelf -lz
