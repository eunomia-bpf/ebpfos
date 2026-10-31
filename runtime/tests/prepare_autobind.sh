#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
AUTOBIND_AVAILABLE=$(free -g | awk '/^Mem:/ {print $7}')
test "$AUTOBIND_AVAILABLE" -ge 6 || { echo 'AUTOBIND needs at least 6 GB available before the build' >&2; exit 1; }
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
: "${AUTOBIND_SOURCE:?set the prepared source tree}"
: "${AUTOBIND_BUILD:?set the one build directory}"
: "${AUTOBIND_INPUTS:?set the durable lane inputs directory}"
PAHOLE=${PAHOLE:-pahole}
AUTOBIND_MODULE_PAHOLE=${AUTOBIND_MODULE_PAHOLE:-$PAHOLE}
BTF_FLAGS='-j2 --btf_features=encode_force,var,float,enum64,decl_tag,type_tag,optimized_func,consistent_func,decl_tag_kfuncs,attributes,global_var'
# Configure with the same encoder used by the build. A missing encoder in an
# inherited recipe otherwise lets Kconfig silently drop kernel and module BTF.
"$AUTOBIND_SOURCE/scripts/config" --file "$AUTOBIND_BUILD/.config" \
 -e DEBUG_INFO_BTF -e DEBUG_INFO_BTF_MODULES
make -C "$AUTOBIND_SOURCE" O="$AUTOBIND_BUILD" LLVM=-18 PAHOLE="$PAHOLE" olddefconfig
# The configured kernel selects its mechanisms. The cold storage controls
# also run with CONFIG_EBPFOS_AUTOBIND disabled. No source instrumentation is used.
make -C "$AUTOBIND_SOURCE" O="$AUTOBIND_BUILD" LLVM=-18 -j4 \
 PAHOLE="$PAHOLE" PAHOLE_FLAGS="$BTF_FLAGS" bzImage modules
mkdir -p "$AUTOBIND_BUILD/l9-module" "$AUTOBIND_BUILD/l9-libbpf" "$AUTOBIND_INPUTS"
cp "$ROOT/runtime/tests/autobind_fixture.c" "$ROOT/runtime/tests/autobind_fixture.h" "$AUTOBIND_BUILD/l9-module/"
printf 'obj-m += autobind_fixture.o\nccflags-y += -fno-lto -I$(srctree)/kernel\n' > "$AUTOBIND_BUILD/l9-module/Makefile"
make -C "$AUTOBIND_SOURCE" O="$AUTOBIND_BUILD" M="$AUTOBIND_BUILD/l9-module" LLVM=-18 \
 PAHOLE="$AUTOBIND_MODULE_PAHOLE" PAHOLE_FLAGS="$BTF_FLAGS" -j2 modules
make -C "$AUTOBIND_SOURCE/tools/lib/bpf" OUTPUT="$AUTOBIND_BUILD/l9-libbpf/" -j2 "$AUTOBIND_BUILD/l9-libbpf/libbpf.a"
clang-18 -D__EXPORTED_HEADERS__ -O2 -static -Wall -Wextra -Werror \
 -I "$AUTOBIND_SOURCE/include/uapi" -I "$AUTOBIND_BUILD/include/generated/uapi" \
 -I "$AUTOBIND_SOURCE/tools/lib" \
 "$ROOT/runtime/tests/autobind_check.c" "$ROOT/runtime/link/kernel_rule.c" \
 "$ROOT/runtime/link/entry_bpf.c" "$AUTOBIND_BUILD/l9-libbpf/libbpf.a" \
 -lelf -lz -lzstd -o "$AUTOBIND_INPUTS/controller"
cp "$AUTOBIND_BUILD/arch/x86/boot/bzImage" "$AUTOBIND_INPUTS/bzImage"
cp "$AUTOBIND_BUILD/.config" "$AUTOBIND_INPUTS/kernel.config"
cp "$AUTOBIND_BUILD/l9-module/autobind_fixture.ko" "$AUTOBIND_INPUTS/fixture.ko"
