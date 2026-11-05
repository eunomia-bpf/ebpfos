# Sourced by tools/compiler.py.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
output=${1:?output required}
mkdir -p "$output"
set -- --cxx "${CXX:-clang++-18}" --llvm-config "${LLVM_CONFIG:-llvm-config-18}"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain elf-link --output "$output/elf-link" "$@"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain elf-prepare.so --output "$output/elf-prepare.so" "$@"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain legacy-compiled-imports --output "$output/compiled-imports" "$@"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain legacy-export-abi --output "$output/export-abi" "$@"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain import-readonly-bodies --output "$output/import-readonly-bodies" "$@"
}
