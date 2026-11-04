# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../../.." && pwd)
clang++-18 -O2 "$root/tools/componentizer/idioms/effect_field_writes.cpp" \
  $(llvm-config-18 --cxxflags --ldflags --system-libs --libs core irreader analysis) \
  -std=c++17 -I "$root/kernel/tools/lib" -I "$root/kernel/tools/include" \
  "${2:?libbpf static archive required}" -lelf -lz -lzstd -o "${1:?output required}"
}
