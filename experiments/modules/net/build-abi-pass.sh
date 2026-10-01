#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
OUT=${1:?output .so path required}
clang++ -fPIC -shared "$ROOT/tools/componentizer/arena_abi_pass.cpp" \
    -o "$OUT" $(llvm-config --cxxflags --ldflags --libs core passes) \
    -Wl,-z,defs
