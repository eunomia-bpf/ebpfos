# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
output=${1:?output executable required}
"${CXX:-clang++-18}" "$root/tools/componentizer/scope/open_field_calls.cpp" \
  $("${LLVM_CONFIG:-llvm-config-18}" --cxxflags --ldflags --system-libs --libs core irreader bitwriter analysis passes transformutils) \
  -I"$root/kernel/tools/lib" -std=c++17 -O2 -l:libbpf.so.1 -lelf -lz -o "$output"
}
