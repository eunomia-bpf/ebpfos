#!/bin/sh
# Build the plugins of the types and kernel-globals stages from this
# checkout with the project's CMake/Ninja toolchain, outside any tree.
# usage: [JOBS=n] build.sh NAME [CXX flags...]
#   -> experiments/lowering-speed/build/NAME/{fences,wide-integers,types,abi,subprograms,kernel-globals}.so
# The CMake folder is build/cmake-NAME; extra flags (for example -g for a
# symbolized profile) go into CMAKE_CXX_FLAGS and leave the code unchanged.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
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
export CCACHE_DIR=/workspaces/store/ccache CCACHE_BASEDIR=/workspaces CCACHE_NOHASHDIR=1 CCACHE_MAXSIZE=20G
cmake -S "$root/tools/componentizer/whole_kernel/llvm_bpf" -B "$work" -G Ninja \
  -DCMAKE_C_COMPILER=clang-18 -DCMAKE_CXX_COMPILER=clang++-18 -DLLVM_BPF_SOURCE=auto \
  -DKERNEL_SOURCE="$root/kernel" -DINPUT_LIBBPF_ARCHIVE= -DINPUT_LIBBPF_DIRECTORY= \
  -DCMAKE_SUPPRESS_REGENERATION=ON $launch "-DCMAKE_CXX_FLAGS=$*" > "$work/configure.log" 2>&1
plugins="fences.so wide-integers.so types.so abi.so subprograms.so kernel-globals.so"
cmake --build "$work" -j "${JOBS:-8}" --target $plugins > "$work/build.log" 2>&1 || { tail -30 "$work/build.log"; exit 1; }
for plugin in $plugins; do
  cp "$work/bin/$plugin" "$out/$plugin"
done
echo "built $out"
