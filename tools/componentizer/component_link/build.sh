# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
clang++ -I"$root/kernel/tools/lib" "$root/tools/componentizer/component_link/link.cpp" \
  "$root/tools/componentizer/btf/btf_model.cpp" -o "${1:?output required}" \
  $(llvm-config --cxxflags --ldflags --libs core irreader bitwriter transformutils ipo linker passes) \
  -Wall -Wextra -Wno-unused-parameter -Wl,-z,defs -l:libbpf.so.1 -lelf -lz
subprograms=${2:-$(dirname "$1")/subprograms.so}
clang++ -shared -fPIC -I"$root/kernel/tools/lib" \
  "$root/tools/componentizer/component_link/subprograms.cpp" \
  -o "$subprograms" $(llvm-config --cxxflags --ldflags --libs core passes) \
  -Wall -Wextra -Wno-unused-parameter -Wl,-z,defs -l:libbpf.so.1 -lelf -lz
}
