#!/bin/sh
set -eu
out=${1:?output .so path required}
clang++ -fPIC -shared tools/componentizer/pipe_pass.cpp -o "$out" \
  $(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs
