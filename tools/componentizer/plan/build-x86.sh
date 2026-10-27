# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
libbpf=$(realpath "${2:-/lib/x86_64-linux-gnu/libbpf.so.1}")
clang++-18 -O2 -fPIC -shared "$root/tools/componentizer/plan/x86_ir_pass.cpp" \
  $(llvm-config-18 --cxxflags --ldflags --system-libs --libs core passes mc mcparser) \
  -std=c++17 -I "$root/kernel/tools/lib" -I "$root/kernel/tools/include" \
  "$libbpf" -lelf -lz -lzstd -Wl,-rpath,"$(dirname -- "$libbpf")" \
  -Wl,-z,defs -o "${1:?output shared library required}"
}
