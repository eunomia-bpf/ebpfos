# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
output=${1:?output executable required}
mkdir -p "$(dirname -- "$output")"
${CXX:-clang++-18} "$root/tools/componentizer/component_link/link_units.cpp" \
 $(${LLVM_CONFIG:-llvm-config-18} --cxxflags --ldflags --libs --system-libs) \
 -std=c++17 -fexceptions -O1 -o "$output"
}
