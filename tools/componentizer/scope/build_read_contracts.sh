#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
output=${1:?output executable required}
"${CXX:-clang++-18}" "$root/tools/componentizer/scope/read_contracts.cpp" \
  $("${LLVM_CONFIG:-llvm-config-18}" --cxxflags --ldflags --system-libs --libs core irreader analysis) \
  -std=c++17 -O2 -Wall -Wextra -Wno-unused-parameter -o "$output"
