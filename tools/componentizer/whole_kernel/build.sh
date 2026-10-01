#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
clang++ "$root/tools/componentizer/whole_kernel/split.cpp" -o "${1:?output required}" \
  $(llvm-config --cxxflags --ldflags --libs core irreader bitwriter transformutils ipo) \
  -Wl,-z,defs
