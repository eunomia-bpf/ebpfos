# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../../.." && pwd)
clang++-18 -O2 -Wall -Wextra -Werror -Wno-unused-parameter \
  "$root/verifier/tools/componentizer/effects/source_effects.cpp" \
  $(llvm-config-18 --cxxflags --ldflags --system-libs --libs core irreader analysis) \
  -std=c++17 -o "${1:?output required}"
}
