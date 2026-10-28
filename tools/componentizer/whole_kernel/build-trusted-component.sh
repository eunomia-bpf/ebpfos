# Sourced by tools/compiler.py.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
output=${1:?output executable required}
mkdir -p "$(dirname -- "$output")"
${CXX:-clang++-18} "$root/tools/componentizer/whole_kernel/trusted_component.cpp" \
 $(${LLVM_CONFIG:-llvm-config-18} --cxxflags --ldflags --system-libs --libs core irreader bitwriter transformutils) \
 -std=c++17 -O1 -o "$output"
}
