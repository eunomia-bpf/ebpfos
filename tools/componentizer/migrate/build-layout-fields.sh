# Sourced by tools/compiler.py.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
output=${1:?output required}
mkdir -p "$output/libbpf"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain libbpf --output "$output/libbpf/libbpf.a"
set -- --cxx "${CXX:-clang++-18}" --llvm-config "${LLVM_CONFIG:-llvm-config-18}"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain core-fields --output "$output/core-fields" "$@"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain side-fields --output "$output/side-fields" "$@"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain object-fields --output "$output/object-fields" "$@"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain layout-types --output "$output/layout-types" "$@"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain typed-kernel-globals --output "$output/typed-kernel-globals" "$@"
}
