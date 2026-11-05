# Sourced by tools/compiler.py.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
output=${1:?output required}
mkdir -p "$(dirname -- "$output")"
if [ -n "${LIBBPF_ARCHIVE:-}" ]; then
  set -- --library "$LIBBPF_ARCHIVE"
else
  set --
fi
set -- "$@" --cxx "${CXX:-clang++-18}" --llvm-config "${LLVM_CONFIG:-llvm-config-18}"
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain native-targets --output "$output" "$@"
}
