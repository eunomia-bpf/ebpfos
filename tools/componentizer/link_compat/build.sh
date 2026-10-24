#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
clang++-18 -O2 -Wall -Wextra -Werror -Wno-unused-parameter \
  "$root/tools/componentizer/link_compat/source_effects.cpp" \
  $(llvm-config-18 --cxxflags --ldflags --system-libs --libs core irreader analysis) \
  -std=c++17 -o "${1:?output required}"
