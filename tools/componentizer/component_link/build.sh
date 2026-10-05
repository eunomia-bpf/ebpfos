#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
clang++ "$root/tools/componentizer/component_link/link.cpp" -o "${1:?output required}" \
  $(llvm-config --cxxflags --ldflags --libs core irreader bitwriter transformutils ipo) \
  -Wall -Wextra -Wno-unused-parameter -Wl,-z,defs -lz
