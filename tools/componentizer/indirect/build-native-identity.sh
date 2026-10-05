#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
clang++ -O2 "$root/tools/componentizer/indirect/native_identity.cpp" \
  -o "${1:?output tool required}" \
  $(llvm-config --cxxflags --ldflags --libs core irreader object debuginfodwarf --system-libs)
