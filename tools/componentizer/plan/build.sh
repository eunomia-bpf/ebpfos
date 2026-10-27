# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
set -eu
out=${1:?usage: build.sh OUTPUT_SO}
clang++ -std=c++17 -fPIC -shared tools/componentizer/plan/inventory_pass.cpp \
  -o "$out" $(llvm-config --cxxflags --ldflags --libs core passes)
}
