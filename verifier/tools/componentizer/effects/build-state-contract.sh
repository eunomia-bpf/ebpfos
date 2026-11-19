# Sourced by the standalone verifier/Makefile state-reader target.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../../.." && pwd)
: "${LIBBPF_A:?set LIBBPF_A to the matched libbpf archive}"
clang++-18 -O2 -Wall -Wextra -Werror -Wno-unused-parameter \
 "$root/verifier/tools/componentizer/effects/state_contract.cpp" \
 $(llvm-config-18 --cxxflags --ldflags --system-libs --libs core irreader analysis) \
 -I "$root/kernel/tools/lib" "$LIBBPF_A" -lelf -lz -lzstd -std=c++17 -o "${1:?output required}"
}
