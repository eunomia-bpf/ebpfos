# Sourced by tools/compiler.py.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
output=${1:?output plugin required}
mkdir -p "$(dirname -- "$output")"
${CXX:-clang++-18} "$root/tools/componentizer/migrate/layout_users.cpp" \
 $(${LLVM_CONFIG:-llvm-config-18} --cxxflags --ldflags --libs --system-libs) \
 /usr/lib/llvm-18/lib/libclang-cpp.so.18.1 -std=c++17 -O1 -shared -fPIC -o "$output"
}
