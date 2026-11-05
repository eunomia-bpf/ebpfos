# Sourced by tools/compiler.py.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
output=${1:?output required}
mkdir -p "$output"
set -- --cxx "${CXX:-clang++-18}" --llvm-config "${LLVM_CONFIG:-llvm-config-18}"
if [ -n "${CLANG_CPP_LIBRARY:-}" ]; then
  set -- "$@" --clang-cpp-library "$CLANG_CPP_LIBRARY"
fi
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain source-context.so --output "$output/source-context.so" "$@"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain source-boundaries.so --output "$output/source-boundaries.so" "$@"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain source-declarations.so --output "$output/source-declarations.so" "$@"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain native-retention.so --output "$output/native-retention.so" "$@"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain native-context-contracts --output "$output/native-context-contracts" "$@"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain native-reference-contracts --output "$output/native-reference-contracts" "$@"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain stock-scope-aliases --output "$output/stock-scope-aliases" "$@"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain apply-context-flags --output "$output/apply-context-flags" "$@"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain native-abi-inventory --output "$output/native-abi-inventory" "$@"
}
