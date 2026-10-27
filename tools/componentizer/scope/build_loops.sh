# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
output=${1:?output executable required}
"${CXX:-clang++-18}" "$root/tools/componentizer/scope/loops.cpp" \
  $("${LLVM_CONFIG:-llvm-config-18}" --cxxflags --ldflags --system-libs --libs core irreader bitwriter analysis transformutils) \
  -I "$root/kernel/tools/lib" -I "$root/kernel/tools/include" \
  -std=c++17 -O2 -Wall -Wextra -Wno-unused-parameter -o "$output"
}
