#!/bin/sh
# SPDX-License-Identifier: MIT
# Build the minimal BusyBox kernel: tinyconfig + configs/busybox-minimal.config (+ $EXTRA_CONFIG fragments).
set -eu
# The verifier contracts use Clang BTF declaration tags.
export LLVM=${LLVM:--18}
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
KERNEL=${1:-"$ROOT/kernel"}
JOBS=${2:-$(nproc)}
OUT=${KERNEL_OUT:-"$ROOT/.build/kernel-busybox-min"}
mkdir -p "$OUT"
make -C "$KERNEL" O="$OUT" tinyconfig
"$KERNEL/scripts/kconfig/merge_config.sh" -m -O "$OUT" "$OUT/.config" "$ROOT/configs/busybox-minimal.config" ${EXTRA_CONFIG:-}
make -C "$KERNEL" O="$OUT" olddefconfig
missing=$(grep -E '^CONFIG_[A-Z0-9_]+=' "$ROOT/configs/busybox-minimal.config" | while read -r l; do grep -qx "$l" "$OUT/.config" || echo "$l"; done)
[ -z "$missing" ] || echo "options not in final config: $missing" >&2
make -C "$KERNEL" O="$OUT" -j"$JOBS" bzImage
echo "image=$OUT/arch/x86/boot/bzImage"
