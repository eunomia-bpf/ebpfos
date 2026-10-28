# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
output=${1:?output directory required}
mkdir -p "$output"
cxx=${CXX:-clang++-18}
llvm_config=${LLVM_CONFIG:-llvm-config-18}
"$cxx" "$root/tools/componentizer/component_link/elf_link.cpp" \
  "$root/tools/componentizer/btf/btf_model.cpp" \
  -I"$root/kernel/tools/lib" -I"$root/kernel/tools/include" \
  $("$llvm_config" --cxxflags --ldflags --system-libs --libs support) \
  -std=c++17 -O2 -Wall -Wextra -Wno-unused-parameter \
  -l:libbpf.so.1 -lelf -lz -o "$output/elf-link"
"$cxx" "$root/tools/componentizer/component_link/elf_prepare.cpp" \
  $("$llvm_config" --cxxflags --ldflags --system-libs --libs core passes irreader) \
  -std=c++17 -O2 -fPIC -shared -Wall -Wextra -Wno-unused-parameter \
  -I"$root/kernel/tools/lib" -l:libbpf.so.1 -lelf -lz -o "$output/elf-prepare.so"
"$cxx" "$root/tools/componentizer/component_link/compiled_imports.cpp" \
  $("$llvm_config" --cxxflags --ldflags --system-libs --libs core irreader bitwriter scalaropts analysis transformutils linker) \
  -std=c++17 -O2 -Wall -Wextra -Wno-unused-parameter \
  -o "$output/compiled-imports"
"$cxx" "$root/tools/componentizer/component_link/export_abi.cpp" \
  $("$llvm_config" --cxxflags --ldflags --system-libs --libs core irreader bitwriter) \
  -std=c++17 -O2 -Wall -Wextra -Wno-unused-parameter \
  -o "$output/export-abi"
"$cxx" "$root/tools/componentizer/component_link/import_readonly_bodies.cpp" \
  -I"$root/kernel/tools/lib" \
  $("$llvm_config" --cxxflags --ldflags --system-libs --libs core irreader bitwriter transformutils) \
  -std=c++17 -O2 -l:libbpf.so.1 -lelf -lz -o "$output/import-readonly-bodies"
}
