# Sourced by tools/compiler.py.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
output=${1:?output required}
mkdir -p "$(dirname -- "$output")"
set -- --cxx "${CXX:-clang++-18}" --llvm-config "${LLVM_CONFIG:-llvm-config-18}" --kernel-source "${KERNEL_SRC:-$root/kernel}"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain native-component --output "$output" "$@"
}
