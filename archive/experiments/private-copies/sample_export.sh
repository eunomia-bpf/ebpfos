#!/bin/sh
# Verify and JIT one census output (A) in KVM against a tree's Native image,
# as the tree's export rule does, into a separate output folder: the pools
# step runs on PREPARED, then census_export writes OUT. The tree is read only.
# usage: sample_export.sh TREE PREPARED OUT   (queue: tools.jobs submit --kvm)
set -eu
tree=$1
prepared=$(realpath "$2")
out=$3
mkdir -p "$out"
out=$(realpath "$out")
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
in=$tree/inputs
python3 -m tools.aot.prepare_image_inputs --inputs "$prepared" --names-tool "$tree/compiler/constant-names" \
  --bindings "$tree/raw/bindings.log" --codegen "$tree/compiler/bpf-codegen" --jobs 16
verifier=$(ls "$tree"/build/kernel/bpf/built-in.a 2>/dev/null || true)
jit=$(ls "$tree"/build/kernel/bpf/core.o "$tree"/build/arch/x86/net/*.o 2>/dev/null || true)
python3 -m tools.aot.census_export --files "$prepared/export/files.json" \
  --constant-pools "$prepared/pools.json" --driver "$in/exporter/image_export" \
  --kernel-image "$in/native.bzImage" --run "$out/verification-kvm" --output "$out/export" \
  --native "$in/native.o" --objtool "$tree/build/tools/objtool/objtool" \
  --config "$tree/kernel.config" --source-config "$tree/kernel.config" \
  --verifier-inputs $verifier --jit-inputs $jit
