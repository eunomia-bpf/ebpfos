# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../../.." && pwd)
output=${1:?output executable required}
"${CXX:-clang++-18}" "$root/verifier/tools/componentizer/scope/compare_records.cpp" \
  $("${LLVM_CONFIG:-llvm-config-18}" --cxxflags --ldflags --system-libs --libs core irreader support) \
  -std=c++17 -O2 -lz -o "$output"
}
