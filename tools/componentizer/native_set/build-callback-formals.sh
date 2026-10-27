# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
build=${1:?usage: build-callback-formals.sh BUILD-DIRECTORY}
mkdir -p "$build"
compiler=${CXX:-clang++-18}
config=${LLVM_CONFIG:-llvm-config-18}
for tool in export inventory test; do
  "$compiler" -O2 $("$config" --cxxflags) -std=c++17 \
    -I "$root/kernel/tools/lib" \
    "$root/tools/componentizer/native_set/${tool}_callback_formals.cpp" \
    $("$config" --ldflags --system-libs --libs core irreader bitwriter transformutils) \
    -l:libbpf.so.1 -lelf -lz -lzstd -o "$build/$tool-callback-formals"
done
}
