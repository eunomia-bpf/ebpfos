#!/bin/sh
set -eu
out=${1:?usage: build.sh OUTPUT_SO}
clang++ -std=c++17 -fPIC -shared tools/componentizer/plan/inventory_pass.cpp \
  -o "$out" $(llvm-config --cxxflags --ldflags --libs core passes)
