# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
set -eu
out=${1:?output executable required}
clang++-18 $(llvm-config-18 --cxxflags) -std=c++17 -O2 -fno-exceptions \
  "$(dirname "$0")/write_type_aliases.cpp" -o "$out" \
  $(llvm-config-18 --ldflags --system-libs --libs core irreader analysis support)
}
