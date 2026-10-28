# Sourced by tools/compiler.py.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
output=${1:?output executable required}
mkdir -p "$(dirname -- "$output")"
${CXX:-clang++-18} "$root/tools/componentizer/component_link/native_component.cpp" \
 -I"${KERNEL_SRC:-$root/kernel}/tools/include/uapi" \
 $(${LLVM_CONFIG:-llvm-config-18} --cxxflags --ldflags --system-libs --libs core support bitwriter) \
 -std=c++17 -O1 -o "$output"
}
