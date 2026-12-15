# Sourced by tools/compiler.py.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../../.." && pwd)
clang++-18 -MMD -MP -MF "$1.d" -O1 -Wall -Wextra -Werror -Wno-unused-parameter $(llvm-config-18 --cxxflags) -std=c++17 \
 -I "$root/kernel/tools/lib" "$root/verifier/tools/componentizer/effects/derived_obligations.cpp" \
 $(llvm-config-18 --ldflags --system-libs --libs support) \
 -l:libbpf.so.1 -lelf -lz -o "${1:?output required}"
}
