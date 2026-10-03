#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
clang++ -fPIC -shared "$root/tools/componentizer/indirect/pass.cpp" \
  -o "${1:?output plugin required}" \
  $(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs
