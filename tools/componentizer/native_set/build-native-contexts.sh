# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
build=${1:?usage: build-native-contexts.sh BUILD-DIRECTORY}
mkdir -p "$build"
cxx=${CXX:-clang++-18};config=${LLVM_CONFIG:-llvm-config-18}
"$cxx" -O1 -shared -fPIC $("$config" --cxxflags) -std=c++17 \
  "$root/tools/componentizer/native_set/source_context_effects.cpp" \
  "${CLANG_CPP_LIBRARY:-$("$config" --libdir)/libclang-cpp.so.18.1}" \
  $("$config" --ldflags --system-libs --libs core) -Wl,-z,defs -o "$build/source-context.so"
"$cxx" -O1 -shared -fPIC $("$config" --cxxflags) -std=c++17 \
  "$root/tools/componentizer/native_set/source_boundaries.cpp" \
  -I "$root/kernel/tools/lib" -I "$root/kernel/tools/include" \
  -l:libbpf.so.1 -lelf -lz \
  $("$config" --ldflags --system-libs --libs core passes) -Wl,-z,defs -o "$build/source-boundaries.so"
"$cxx" -O1 -shared -fPIC $("$config" --cxxflags) -std=c++17 \
  "$root/tools/componentizer/native_set/source_declarations.cpp" \
  "${CLANG_CPP_LIBRARY:-$("$config" --libdir)/libclang-cpp.so.18.1}" \
  $("$config" --ldflags --system-libs --libs core) -Wl,-z,defs -o "$build/source-declarations.so"
"$cxx" -O1 -shared -fPIC $("$config" --cxxflags) -std=c++17 \
  "$root/tools/componentizer/native_set/native_retention.cpp" \
  $("$config" --ldflags --system-libs --libs core passes) -Wl,-z,defs -o "$build/native-retention.so"
for name in native_context_contracts native_reference_contracts stock_scope_aliases apply_context_flags native_abi_inventory; do
  "$cxx" -O1 $("$config" --cxxflags) -std=c++17 -I "$root/kernel/tools/lib" \
    "$root/tools/componentizer/native_set/$name.cpp" \
    $("$config" --ldflags --system-libs --libs core irreader object) \
    -l:libbpf.so.1 -lelf -lz -o "$build/$(printf '%s' "$name" | tr '_' '-')"
done
}
