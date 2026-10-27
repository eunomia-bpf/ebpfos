# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
clang++ -O2 -shared -fPIC -I"$root/kernel/tools/lib" \
  "$root/tools/componentizer/static_calls/pass.cpp" -o "${1:?plugin output required}" \
  $(llvm-config --cxxflags --ldflags --libs core analysis passes transformutils mc mcparser x86) \
  -Wall -Wextra -Wno-unused-parameter -Wl,-z,defs -l:libbpf.so.1 -lelf -lz
}
