#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
output=${1:?output executable required}
mkdir -p "$(dirname -- "$output")"
${CXX:-clang++-18} "$root/tools/componentizer/component_link/native_version.cpp" \
 $(${LLVM_CONFIG:-llvm-config-18} --cxxflags --ldflags --libs all --system-libs) \
 -std=c++17 -O1 -o "$output"
