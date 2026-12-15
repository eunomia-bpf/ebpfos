#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
: "${F8_KERNEL_SOURCE:?matched module SDK source}"
: "${F8_KERNEL_BUILD:?matched module SDK output}"
: "${F8_INPUTS:?durable input directory}"
: "${F8_KERNEL_BTF:=$F8_KERNEL_BUILD/vmlinux}"
mkdir -p "$F8_INPUTS/build"
F8_INPUTS=$(cd "$F8_INPUTS" && pwd)
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
plugin=$(python3 -c 'from tools import toolchain; print(toolchain.path("source-context.so"))')
library=$(python3 -c 'from tools import toolchain; print(toolchain.path("libbpf"))')
uapi=$(dirname "$(dirname "$library")")/uapi
make -C "$ROOT/verifier" ../.build/verifier/derived-obligations
sh "$ROOT/verifier/runtime/tests/prepare_contract_module.sh" "$F8_KERNEL_SOURCE" "$F8_KERNEL_BUILD" \
 "$F8_INPUTS/build" f8 context "-Xclang -load -Xclang $plugin -Xclang -add-plugin -Xclang ebpfos-source-context-effects"
"$ROOT/.build/verifier/derived-obligations" --btf "$F8_KERNEL_BTF"  --source-facts "$F8_INPUTS/build/context_contract_fixture.o.source-facts.json"  --source-facts "$F8_INPUTS/build/context_contract_methods.o.source-facts.json"  --output "$F8_INPUTS/derived-contexts.json" --entry-header "$F8_INPUTS/build/derived_contexts.h"
for variant in good badref badrcu badcycle; do
 case "$variant" in good) mode=0;; badref) mode=1;; badrcu) mode=2;; badcycle) mode=3;; esac
 clang-18 -O2 -g -fno-strict-overflow -target bpf -DCASE="$mode" \
  -I "$uapi" -I "$ROOT/kernel/tools/lib" -I /usr/include/x86_64-linux-gnu \
  -c "$ROOT/runtime/tests/context_contract_entry.bpf.c" -o "$F8_INPUTS/$variant.o"
done
clang-18 -D__EXPORTED_HEADERS__ -O2 -g -static -Wall -Wextra -Werror \
 -I "$F8_INPUTS/build" -I "$uapi" -idirafter "$ROOT/kernel/include/uapi" -I "$ROOT/kernel/tools/lib" -I "$ROOT/runtime/link" \
 "$ROOT/verifier/runtime/tests/context_contract_check.c" "$ROOT/verifier/runtime/link/context_contract.c" \
 "$ROOT/verifier/runtime/link/context_admission.c" "$ROOT/runtime/link/component_version.c" \
 "$ROOT/runtime/link/kernel_rule.c" "$ROOT/runtime/link/cgroup_rule.c" "$ROOT/runtime/link/entry_bpf.c" \
 "$library" -lelf -lz -lzstd -lpthread -o "$F8_INPUTS/controller"
cp "$F8_INPUTS/build/f8_fixture.ko" "$F8_INPUTS/fixture.ko"
