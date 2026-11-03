# Sourced by tools/compiler.py; build the modified upstream LLVM BPF target.
compiler_command() {
set -eu
if [ "$#" -lt 3 ]; then
  echo 'usage: whole-kernel build-native-backend OUTPUT PATCHED_BPF_SOURCE BUILD_DIRECTORY [JOBS]' >&2
  return 2
fi
compiler_output=$1
compiler_source=$2
compiler_build=$3
compiler_jobs=${4:-2}
compiler_root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
mkdir -p "$compiler_build/libbpf"
make -s -C "$compiler_root/kernel/tools/lib/bpf" \
  OUTPUT="$(realpath "$compiler_build/libbpf")/" \
  "$(realpath "$compiler_build/libbpf")/libbpf.a"
cmake -S "$compiler_root/tools/componentizer/whole_kernel/llvm_bpf" \
  -B "$compiler_build" -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_CXX_COMPILER=clang++-18 -DCMAKE_C_COMPILER=clang-18 \
  -DLLVM_DIR="$(llvm-config-18 --cmakedir)" -DLLVM_BPF_SOURCE="$compiler_source"
cmake --build "$compiler_build" --target bpf-codegen -j "$compiler_jobs"
# Retained compiler profiles can hardlink the previous output. Replace its
# directory entry rather than truncating that shared inode during a rebuild.
compiler_staging=$(mktemp "$compiler_output.XXXXXX")
if cp -p "$compiler_build/bpf-codegen" "$compiler_staging" &&
   mv -fT "$compiler_staging" "$compiler_output"; then
  :
else
  compiler_status=$?
  rm -f "$compiler_staging"
  return "$compiler_status"
fi
}
