# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
build=${1:?usage: build-string-contracts.sh BUILD-DIRECTORY}
mkdir -p "$build"
compiler=${CXX:-clang++-18}
config=${LLVM_CONFIG:-llvm-config-18}
"$compiler" -O2 -shared -fPIC $("$config" --cxxflags) -std=c++17 \
  -I "${CLANG_INCLUDE_DIR:-$("$config" --includedir)}" \
  "$root/tools/componentizer/native_set/format_contracts.cpp" \
  "${CLANG_CPP_LIBRARY:-$("$config" --libdir)/libclang-cpp.so.18.1}" \
  $("$config" --ldflags --system-libs --libs core) -Wl,-z,defs -o "$build/format-contracts.so"
for pair in export_string_contracts:export-string-contracts test_string_contract_calls:test-string-contract-calls; do
  source=${pair%:*}; output=${pair#*:}
  "$compiler" -O2 $("$config" --cxxflags) -std=c++17 -I "$root/kernel/tools/lib" \
    "$root/tools/componentizer/native_set/$source.cpp" \
    $("$config" --ldflags --system-libs --libs core passes irreader bitwriter) \
    -l:libbpf.so.1 -lelf -lz -o "$build/$output"
done
}
