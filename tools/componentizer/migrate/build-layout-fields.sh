# Sourced by tools/compiler.py.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
output=${1:?output directory required}
mkdir -p "$output/libbpf"
output=$(CDPATH='' cd -- "$output" && pwd)
python3 "$root/tools/compiler.py" migrate build-core-fields "$output/core-fields"
python3 "$root/tools/compiler.py" migrate build-side-fields "$output/side-fields"
python3 "$root/tools/compiler.py" migrate build-object-fields "$output/object-fields"
python3 "$root/tools/compiler.py" migrate build-layout-types "$output/layout-types"
make -s -C "$root/kernel/tools/lib/bpf" OUTPUT="$output/libbpf/" \
 EXTRA_CFLAGS=-fPIC "$output/libbpf/libbpf.a"
${CXX:-clang++-18} "$root/tools/componentizer/native_set/typed_kernel_globals.cpp" \
 -I"$root/kernel/tools/lib" -I"$root/kernel/tools/include/uapi" \
 $(${LLVM_CONFIG:-llvm-config-18} --cxxflags --ldflags --libs --system-libs) \
 -std=c++17 -fexceptions -O1 "$output/libbpf/libbpf.a" -lelf -ldw -lz -lzstd \
 -o "$output/typed-kernel-globals"
}
