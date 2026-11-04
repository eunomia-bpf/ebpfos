#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
: "${F8_KERNEL_SOURCE:?matched module SDK source}"
: "${F8_KERNEL_BUILD:?matched module SDK output}"
: "${F8_INPUTS:?durable input directory}"
: "${F8_KERNEL_BTF:=$F8_KERNEL_BUILD/vmlinux}"
PAHOLE=${PAHOLE:-pahole}
mkdir -p "$F8_INPUTS/build/libbpf"
python3 "$ROOT/tools/compiler.py" native-set build-native-contexts "$F8_INPUTS/build"
python3 "$ROOT/tools/compiler.py" effects build-derived-obligations "$F8_INPUTS/build/derived-obligations"
cp "$ROOT/runtime/tests/context_contract_fixture.c" "$ROOT/runtime/tests/context_contract_fixture.h" \
 "$ROOT/runtime/tests/context_contract_methods.c" "$F8_INPUTS/build/"
printf 'obj-m += f8_fixture.o\nf8_fixture-y := context_contract_fixture.o context_contract_methods.o\nccflags-y += -fno-lto -Xclang -load -Xclang $(F8_SOURCE_PLUGIN) -Xclang -add-plugin -Xclang ebpfos-source-context-effects\n' > "$F8_INPUTS/build/Makefile"
make -C "$F8_KERNEL_SOURCE" O="$F8_KERNEL_BUILD" M="$F8_INPUTS/build" LLVM=-18 PAHOLE="$PAHOLE" \
 F8_SOURCE_PLUGIN="$F8_INPUTS/build/source-context.so" PAHOLE_FLAGS='-j2 --btf_features=encode_force,var,float,enum64,decl_tag,type_tag,optimized_func,consistent_func,decl_tag_kfuncs,attributes,global_var' -j2 modules
"$F8_INPUTS/build/derived-obligations" --btf "$F8_KERNEL_BTF"  --source-facts "$F8_INPUTS/build/context_contract_fixture.o.source-facts.json"  --source-facts "$F8_INPUTS/build/context_contract_methods.o.source-facts.json"  --output "$F8_INPUTS/derived-contexts.json" --entry-header "$F8_INPUTS/build/derived_contexts.h"
make -C "$ROOT/kernel/tools/lib/bpf" OUTPUT="$F8_INPUTS/build/libbpf/" \
 EXTRA_CFLAGS=-fPIC -j2 "$F8_INPUTS/build/libbpf/libbpf.a"
for variant in good badref badrcu badcycle; do
 case "$variant" in good) mode=0;; badref) mode=1;; badrcu) mode=2;; badcycle) mode=3;; esac
 clang-18 -O2 -g -fno-strict-overflow -target bpf -DCASE="$mode" \
  -I "$ROOT/kernel/tools/include/uapi" -I "$ROOT/kernel/tools/lib" -I /usr/include/x86_64-linux-gnu \
  -c "$ROOT/runtime/tests/context_contract_entry.bpf.c" -o "$F8_INPUTS/$variant.o"
done
clang-18 -D__EXPORTED_HEADERS__ -O2 -g -static -Wall -Wextra -Werror \
 -I "$F8_INPUTS/build" -I "$ROOT/kernel/include/uapi" -I "$ROOT/kernel/tools/lib" -I "$ROOT/runtime/link" \
 "$ROOT/verifier/runtime/tests/context_contract_check.c" "$ROOT/verifier/runtime/link/context_contract.c" \
 "$ROOT/verifier/runtime/link/context_admission.c" "$ROOT/runtime/link/component_version.c" \
 "$ROOT/runtime/link/kernel_rule.c" "$ROOT/runtime/link/cgroup_rule.c" "$ROOT/runtime/link/entry_bpf.c" \
 "$F8_INPUTS/build/libbpf/libbpf.a" -lelf -lz -lzstd -lpthread -o "$F8_INPUTS/controller"
cp "$F8_INPUTS/build/f8_fixture.ko" "$F8_INPUTS/fixture.ko"
