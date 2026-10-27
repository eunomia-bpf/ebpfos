# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
# SPDX-License-Identifier: GPL-2.0-only
set -eu
out=${1:?usage: build-asm-files.sh OUTPUT_DIRECTORY}
mkdir -p "$out"
clang++-18 tools/componentizer/plan/asm_file_census.cpp -o "$out/census" \
  $(llvm-config-18 --cxxflags --ldflags --libs core irreader object mc mcparser mcdisassembler x86 support --system-libs) \
  -std=c++17 -O2
clang++-18 tools/componentizer/plan/asm_module_object.cpp -o "$out/module-object" \
  $(llvm-config-18 --cxxflags --ldflags --libs core irreader object mc mcparser x86 support --system-libs) \
  -std=c++17 -O2
clang++-18 tools/componentizer/plan/asm_file_lift.cpp -o "$out/lift" \
  $(llvm-config-18 --cxxflags --ldflags --libs core irreader bitwriter object mc mcdisassembler x86 support transformutils analysis debuginfodwarf --system-libs) \
  -std=c++17 -O2
}
