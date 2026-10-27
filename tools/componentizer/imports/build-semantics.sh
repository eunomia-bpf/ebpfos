# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
clang++ -O2 -Wall -Wextra -Werror -Wno-unused-parameter -std=c++17 \
  "$root/tools/componentizer/imports/semantics.cpp" -o "${1:?output required}" \
  $(llvm-config --cxxflags --ldflags --libs support) -Wl,-z,defs
}
