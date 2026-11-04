#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Prepare L7 against an already built kernel with overlayfs and namespaces.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
HANDLE_KERNEL_SOURCE=${HANDLE_KERNEL_SOURCE:-$ROOT/kernel}
: "${HANDLE_KERNEL_BUILD:?set HANDLE_KERNEL_BUILD to the matched kernel output}"
: "${HANDLE_INPUTS:?set HANDLE_INPUTS to durable inputs under /workspaces}"
HANDLE_SCRATCH=${HANDLE_SCRATCH:-/var/tmp/ebpfos-handle/prepare}
PAHOLE=${PAHOLE:-pahole}
mkdir -p "$HANDLE_INPUTS" "$HANDLE_SCRATCH/module" "$HANDLE_SCRATCH/libbpf"
cp "$ROOT/runtime/tests/handle_binding_fixture.c" "$ROOT/runtime/tests/handle_binding_fixture.h" "$HANDLE_SCRATCH/module/"
printf 'obj-m += handle_binding_fixture.o\nccflags-y += -fno-lto\n' > "$HANDLE_SCRATCH/module/Makefile"
make -C "$HANDLE_KERNEL_SOURCE" O="$HANDLE_KERNEL_BUILD" M="$HANDLE_SCRATCH/module" LLVM=-18 \
 PAHOLE="$PAHOLE" PAHOLE_FLAGS='-j2 --btf_features=encode_force,var,float,enum64,decl_tag,type_tag,optimized_func,consistent_func,decl_tag_kfuncs,attributes,global_var' -j2 modules
make -C "$HANDLE_KERNEL_SOURCE/tools/lib/bpf" OUTPUT="$HANDLE_SCRATCH/libbpf/" -j2
clang-18 -D__EXPORTED_HEADERS__ -O2 -static -Wall -Wextra -Werror \
 -I "$HANDLE_KERNEL_SOURCE/include/uapi" -I "$HANDLE_KERNEL_BUILD/include/generated/uapi" \
 -I "$HANDLE_KERNEL_SOURCE/tools/lib" \
 "$ROOT/runtime/tests/handle_binding_check.c" "$ROOT/runtime/link/kernel_rule.c" \
 "$ROOT/runtime/link/cgroup_rule.c" "$ROOT/runtime/link/entry_bpf.c" \
 "$HANDLE_SCRATCH/libbpf/libbpf.a" -lelf -lz -lzstd -o "$HANDLE_SCRATCH/controller"
cp "$HANDLE_SCRATCH/controller" "$HANDLE_SCRATCH/module/handle_binding_fixture.ko" "$HANDLE_INPUTS/"
cp "$HANDLE_KERNEL_BUILD/arch/x86/boot/bzImage" "$HANDLE_KERNEL_BUILD/vmlinux" "$HANDLE_INPUTS/"
cp "$HANDLE_KERNEL_BUILD/.config" "$HANDLE_INPUTS/kernel.config"
