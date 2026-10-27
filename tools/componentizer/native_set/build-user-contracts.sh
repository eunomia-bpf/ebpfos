# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
build=${1:?usage: build-user-contracts.sh BUILD-DIRECTORY}
mkdir -p "$build"
compiler=${CXX:-clang++-18}
config=${LLVM_CONFIG:-llvm-config-18}
"$compiler" -O1 $("$config" --cxxflags) -std=c++17 -I "$root/kernel/tools/lib" \
  "$root/tools/componentizer/native_set/infer_user_contracts.cpp" \
  $("$config" --ldflags --system-libs --libs core irreader) \
  -l:libbpf.so.1 -lelf -lz -o "$build/infer-user-contracts"
}
