# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
# Build entry tools with their relative headers,then expose the names used by
# the shared preparation pipeline without borrowing older alias targets.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
output=${1:?output directory required}
mkdir -p "$output"
cxx=${CXX:-clang++-18}
llvm_config=${LLVM_CONFIG:-llvm-config-18}
kernel=${KERNEL_SRC:-$root/kernel}
for source in entry_abi entry_points register_entry private_arguments process_version_router; do
 name=$(printf '%s' "$source" | tr _ -)
 "$cxx" "$root/tools/componentizer/component_link/$source.cpp" \
  -I"$kernel/include/uapi" -I"$kernel/tools/lib" -I"$kernel/tools/include" \
  $("$llvm_config" --cxxflags --ldflags --system-libs --libs core irreader support bitwriter passes ipo linker) \
  -std=c++17 -fexceptions -O2 -l:libbpf.so.1 -lelf -lz -lzstd -o "$output/$name"
done

ln -sf entry-points "$output/entry-points-emitted"
ln -sf register-entry "$output/register-entry-tested"
}
