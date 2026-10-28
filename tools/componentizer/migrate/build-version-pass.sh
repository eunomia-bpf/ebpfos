# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
clang++ -O2 -I"$root/kernel/tools/lib" \
  "$root/tools/componentizer/btf/btf_model.cpp" "$root/tools/componentizer/migrate/version_pass.cpp" \
  $(llvm-config --cxxflags --ldflags --libs core passes bitwriter support) -std=c++17 \
  -l:libbpf.so.1 -lelf -lz -o "${1:?output binary}"
}
