#!/bin/sh
# Build compiler tools from this checkout with the project's CMake/Ninja
# toolchain into archive/experiments/private-copies/build/NAME, outside any tree.
# usage: [JOBS=n] build.sh NAME TARGET...
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=$(git -C "$here" rev-parse --show-toplevel)
name=$1
shift
work=$here/build/cmake-$name
out=$here/build/$name
mkdir -p "$work" "$out"
if command -v ccache >/dev/null; then
  launch="-DCMAKE_C_COMPILER_LAUNCHER=ccache -DCMAKE_CXX_COMPILER_LAUNCHER=ccache"
else
  launch="-UCMAKE_C_COMPILER_LAUNCHER -UCMAKE_CXX_COMPILER_LAUNCHER"
fi
cmake -S "$root/tools/componentizer/whole_kernel/llvm_bpf" -B "$work" -G Ninja \
  -DCMAKE_C_COMPILER=clang-18 -DCMAKE_CXX_COMPILER=clang++-18 -DLLVM_BPF_SOURCE=auto \
  -DKERNEL_SOURCE="$root/kernel" -DINPUT_LIBBPF_ARCHIVE= -DINPUT_LIBBPF_DIRECTORY= \
  -DCMAKE_SUPPRESS_REGENERATION=ON $launch > "$work/configure.log" 2>&1
cmake --build "$work" -j "${JOBS:-8}" --target "$@" > "$work/build.log" 2>&1 || { grep -A5 'error:' "$work/build.log" | head -30; exit 1; }
for target in "$@"; do
  cp "$work/bin/$target" "$out/$target"
done
echo "built $out"
