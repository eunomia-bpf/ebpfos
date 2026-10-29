# Sourced by tools/compiler.py.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
output=${1:?output executable required}
mkdir -p "$(dirname -- "$output")"
library=${LIBBPF_ARCHIVE:-}
if [ -z "$library" ]; then
 library=$(realpath -m "${output}.libbpf")
 mkdir -p "$library"
 make -s -C "$root/kernel/tools/lib/bpf" OUTPUT="$library/" "$library/libbpf.a"
 library="$library/libbpf.a"
fi
${CXX:-clang++-18} "$root/tools/componentizer/whole_kernel/native_targets.cpp" \
 -I"$root/kernel/tools/lib" \
 $(${LLVM_CONFIG:-llvm-config-18} --cxxflags --ldflags --system-libs --libs support) \
 -std=c++17 -O1 "$library" -lelf -lz -lzstd -o "$output"
}
