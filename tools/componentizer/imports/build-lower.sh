#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
clang++ -fPIC -shared "$root/tools/componentizer/imports/lower.cpp" \
  -o "${1:?output plugin required}" \
  $(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs
