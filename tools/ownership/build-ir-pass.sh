#!/bin/sh
set -eu
out=${1:?output .so path required}
clang++ -fPIC -shared tools/ownership/ir_pass.cpp -o "$out" \
  $(llvm-config --cxxflags --ldflags --libs core analysis passes) \
  -Wl,-z,defs
