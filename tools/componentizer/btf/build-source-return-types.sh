# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
build=${1:?usage: build-source-return-types.sh BUILD-DIRECTORY}
mkdir -p "$build"
clang++ -O2 -shared -fPIC $(llvm-config --cxxflags) -std=c++17 \
  "$root/tools/componentizer/source_return_types.cpp" \
  $(llvm-config --ldflags --system-libs --libs core passes) -Wl,-z,defs \
  -o "$build/source_return_types.so"
}
