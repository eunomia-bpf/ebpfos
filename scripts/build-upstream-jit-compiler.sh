#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
KERNEL=${1:?pinned Linux source tree required}
OUTPUT=${2:?compiler service output required}
INCLUDE=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-upstream-jit.XXXXXX")
trap 'rm -rf -- "$INCLUDE"' EXIT HUP INT TERM

test -f "$KERNEL/kernel/bpf/verifier.c"
test -f "$KERNEL/arch/x86/net/bpf_jit_comp.c"
test -f "$KERNEL/include/uapi/linux/bpf.h"
test -f "$KERNEL/include/uapi/linux/ebpfos.h"
test -f "$KERNEL/tools/include/nolibc/nolibc.h"
test ! -L "$OUTPUT"
mkdir -p "$INCLUDE/linux" "$(dirname -- "$OUTPUT")"
cp "$KERNEL/include/uapi/linux/bpf.h" "$INCLUDE/linux/bpf.h"
cp "$KERNEL/include/uapi/linux/ebpfos.h" "$INCLUDE/linux/ebpfos.h"
verifier_sha=$(sha256sum "$KERNEL/kernel/bpf/verifier.c" | awk '{print $1}')
jit_sha=$(sha256sum "$KERNEL/arch/x86/net/bpf_jit_comp.c" | awk '{print $1}')
cc -Os -fno-asynchronous-unwind-tables -fno-ident -nostdlib -static \
	-Wall -Wextra -Werror \
	-include "$KERNEL/tools/include/nolibc/nolibc.h" \
	-I"$ROOT/cmd" -I"$INCLUDE" -I"$KERNEL/tools/include/nolibc" \
	-DEBPFOS_LINUX_VERIFIER_SOURCE_SHA256="\"$verifier_sha\"" \
	-DEBPFOS_LINUX_X86_JIT_SOURCE_SHA256="\"$jit_sha\"" \
	"$ROOT/cmd/ebpfos-upstream-jit-compiler.c" \
	"$ROOT/cmd/ebpfos-sha256.c" -lgcc -o "$OUTPUT"
printf '%s\n' "EBPFOS_UPSTREAM_JIT_COMPILER_BUILD_PASS"
