#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
: "${F8_KERNEL_SOURCE:?matched module SDK source}"
: "${F8_KERNEL_BUILD:?matched module SDK output}"
: "${F8_INPUTS:?durable input directory}"
: "${F8_KERNEL_BTF:=$F8_KERNEL_BUILD/vmlinux}"
PAHOLE=${PAHOLE:-pahole}
mkdir -p "$F8_INPUTS/build"
F8_INPUTS=$(cd "$F8_INPUTS" && pwd)
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
plugin=$(python3 -c 'from tools import toolchain; print(toolchain.path("source-context.so"))')
library=$(python3 -c 'from tools import toolchain; print(toolchain.path("libbpf"))')
uapi=$(dirname "$(dirname "$library")")/uapi
make -C "$ROOT/verifier" ../.build/verifier/derived-obligations
python3 - "$F8_KERNEL_BUILD" "$F8_INPUTS/build" <<'END'
from pathlib import Path
import sys
from runtime.native.native_build import additional_symbols
build, out = map(Path, sys.argv[1:])
additional_symbols(build/'vmlinux.symvers', build/'Module.symvers', out/'sdk.symvers')
END
release=$(cut -d '"' -f 2 "$F8_KERNEL_BUILD/include/generated/utsrelease.h")
for file in context_contract_fixture.c context_contract_methods.c context_contract_fixture.h; do
 ln -sfn "$ROOT/runtime/tests/$file" "$F8_INPUTS/build/$file"
done
printf 'obj-m += f8_fixture.o\nf8_fixture-y := context_contract_fixture.o context_contract_methods.o\nccflags-y += -fno-lto -Xclang -load -Xclang $(F8_SOURCE_PLUGIN) -Xclang -add-plugin -Xclang ebpfos-source-context-effects\n' > "$F8_INPUTS/build/Makefile"
make -C "$F8_KERNEL_SOURCE" O="$F8_KERNEL_BUILD" M="$F8_INPUTS/build" LLVM=-18 PAHOLE="$PAHOLE" \
 KERNELRELEASE="$release" KBUILD_EXTRA_SYMBOLS="$F8_INPUTS/build/sdk.symvers" \
 F8_SOURCE_PLUGIN="$plugin" PAHOLE_FLAGS='-j2 --btf_features=encode_force,var,float,enum64,decl_tag,type_tag,optimized_func,consistent_func,decl_tag_kfuncs,attributes,global_var' -j2 modules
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
