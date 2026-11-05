# Sourced by tools/compiler.py; retain the legacy arguments and binary.
compiler_command() {
set -eu
if [ "$#" -lt 3 ]; then
  echo 'usage: whole-kernel build-native-backend OUTPUT PATCHED_BPF_SOURCE BUILD_DIRECTORY [JOBS]' >&2
  return 2
fi
compiler_root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
PYTHONPATH="$compiler_root${PYTHONPATH:+:$PYTHONPATH}" CMAKE_BUILD_PARALLEL_LEVEL="${4:-2}" LLVM_BPF_SOURCE="$2" "${PYTHON:-python3}" -m tools.toolchain bpf-codegen --output "$1"
}
