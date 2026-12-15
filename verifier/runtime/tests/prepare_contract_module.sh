#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Build a two-object contract fixture against the selected module SDK.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
source=$1 build=$2 out=$3 name=$4 kind=$5 flags=${6:-}
PAHOLE=${PAHOLE:-pahole}
python3 - "$build" "$out" <<'END'
from pathlib import Path
import sys
from runtime.native.native_build import additional_symbols
build, out = map(Path, sys.argv[1:])
additional_symbols(build/'vmlinux.symvers', build/'Module.symvers', out/'sdk.symvers')
END
release=$(cut -d '"' -f 2 "$build/include/generated/utsrelease.h")
for file in ${kind}_contract_fixture.c ${kind}_contract_methods.c ${kind}_contract_fixture.h; do
 ln -sfn "$ROOT/runtime/tests/$file" "$out/$file"
done
printf 'obj-m += %s_fixture.o\n%s_fixture-y := %s_contract_fixture.o %s_contract_methods.o\nccflags-y += -fno-lto %s\n' \
 "$name" "$name" "$kind" "$kind" "$flags" > "$out/Makefile"
make -C "$source" O="$build" M="$out" LLVM=-18 PAHOLE="$PAHOLE" \
 KERNELRELEASE="$release" KBUILD_EXTRA_SYMBOLS="$out/sdk.symvers" \
 PAHOLE_FLAGS='-j2 --btf_features=encode_force,var,float,enum64,decl_tag,type_tag,optimized_func,consistent_func,decl_tag_kfuncs,attributes,global_var' -j2 modules
