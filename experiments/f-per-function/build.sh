#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
out=${1:?output .so path required}
clang++ -fPIC -shared "$root/experiments/f-per-function/unit_pass.cpp" -o "$out" \
  $(llvm-config --cxxflags --ldflags --libs core passes ipo) -Wl,-z,defs
