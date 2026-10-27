# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
clang++ -g -rdynamic "$root/tools/componentizer/whole_kernel/split.cpp" -o "${1:?output required}" \
  $(llvm-config --cxxflags --ldflags --libs core irreader bitwriter transformutils ipo) \
  -Wl,-z,defs
}
