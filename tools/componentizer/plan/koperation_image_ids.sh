# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
# SPDX-License-Identifier: GPL-2.0-only
# Read KOperation BTF IDs from the image that will actually boot in KVM.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
image=${1:?kernel bzImage required}
bindings=${2:-}
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
core_bindings=
if [ -n "$bindings" ]; then
  core_bindings=$(dirname -- "$bindings")/core-btf-bindings.tsv
fi
if [ -z "$bindings" ] || [ ! -f "$core_bindings" ]; then
  # Use the lifter's MC catalog even before the compiler driver has built
  # its plugin. Older supplied manifests also use this compiler-emitted
  # required baseline; their optional manifest remains the caller's input.
  clang++ -O2 "$root/tools/componentizer/plan/koperation_bindings.cpp" \
    -o "$scratch/bindings" \
    $(llvm-config --cxxflags --ldflags --libs core passes mc mcparser x86) -Wl,-z,defs
  "$scratch/bindings" "$scratch"
  if [ -z "$bindings" ]; then bindings=$scratch/btf-bindings.tsv; fi
  core_bindings=$scratch/core-btf-bindings.tsv
fi
"$root/kernel/scripts/extract-vmlinux" "$image" > "$scratch/vmlinux"
cc -O2 -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
  -o "$scratch/btf-id" "$root/tools/componentizer/plan/koperation_btf_id.c" \
  -l:libbpf.so.1 -lelf -lz
tab=$(printf '\t')
while IFS="$tab" read -r operation descriptor; do
  [ "$operation" != operation ] || continue
  id=$("$scratch/btf-id" "$scratch/vmlinux" "$descriptor")
  printf '%s\t%s\n' "$operation" "$id"
done < "$core_bindings"
# The C++ catalog supplies opcode descriptors and their proof ABIs.
# Missing symbols or incompatible ABIs leave those optional operations absent.
while IFS="$tab" read -r recipe opcode encoding operation descriptor service abi; do
  [ "$recipe" != recipe_id ] || continue
  if id=$("$scratch/btf-id" "$scratch/vmlinux" "$descriptor" "$abi") &&
     { [ "$service" = - ] ||
       "$scratch/btf-id" "$scratch/vmlinux" "$service" "$abi" >/dev/null; }; then
    printf '%s\t%s\n' "$operation" "$id"
  fi
done < "$bindings"
}
