# Sourced by tools/compiler.py.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
output=${1:?output executable required}
mkdir -p "$(dirname -- "$output")"
${CXX:-clang++-18} "$root/tools/componentizer/migrate/object_fields.cpp" \
 $(${LLVM_CONFIG:-llvm-config-18} --cxxflags --ldflags --libs --system-libs) \
 -std=c++17 -fexceptions -O1 -o "$output"
}
