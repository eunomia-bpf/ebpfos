# Sourced by tools/compiler.py.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
output=${1:?output executable required}
mkdir -p "$(dirname -- "$output")"
${CXX:-clang++-18} "$root/tools/componentizer/migrate/owned_components.cpp" \
 "$root/tools/componentizer/btf/btf_model.cpp" -I"$root/kernel/tools/lib" \
 $(${LLVM_CONFIG:-llvm-config-18} --cxxflags --ldflags --libs --system-libs) \
 -std=c++17 -fexceptions -O1 -l:libbpf.so.1 -lelf -lz -o "$output"
}
