# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
build=${1:?usage: build-formatted-lists.sh BUILD-DIRECTORY}
mkdir -p "$build"
compiler=${CXX:-clang++-18}
config=${LLVM_CONFIG:-llvm-config-18}
for pair in formatted_list_entries:formatted-list-entries test_formatted_list_calls:test-formatted-list-calls; do
  source=${pair%:*}; output=${pair#*:}
  "$compiler" -O2 $("$config" --cxxflags) -std=c++17 -I "${LIBBPF_INCLUDE_DIR:-$root/kernel/tools/lib}" \
    "$root/tools/componentizer/native_set/$source.cpp" \
    $("$config" --ldflags --system-libs --libs core passes irreader bitwriter) \
    -l:libbpf.so.1 -lelf -lz -o "$build/$output"
done
}
