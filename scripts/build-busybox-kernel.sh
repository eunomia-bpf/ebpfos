#!/bin/sh
# SPDX-License-Identifier: MIT
# Build the minimal BusyBox kernel: tinyconfig + configs/busybox-minimal.config (+ $EXTRA_CONFIG fragments).
set -eu
# The verifier contracts use Clang BTF declaration tags.
export LLVM=${LLVM:--18}
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
KERNEL=${1:-"$ROOT/kernel"}
JOBS=${2:-$(nproc)}
OUT=${KERNEL_OUT:-"/workspaces/${LANE:-IMAGE}-inputs/build"}
case "$OUT" in
	/*) ;;
	*) OUT="$ROOT/$OUT" ;;
esac
mkdir -p "$OUT"
# Reuse a supplied configuration; do not reset another producer's inputs.
fresh=
if [ ! -f "$OUT/.config" ]; then
 fresh=1
 make -C "$KERNEL" O="$OUT" tinyconfig
 "$KERNEL/scripts/kconfig/merge_config.sh" -m -O "$OUT" "$OUT/.config" \
  "$ROOT/configs/busybox-minimal.config" ${EXTRA_CONFIG:-}
elif [ -n "${EXTRA_CONFIG:-}" ]; then
 "$KERNEL/scripts/kconfig/merge_config.sh" -m -O "$OUT" "$OUT/.config" ${EXTRA_CONFIG}
fi
make -C "$KERNEL" O="$OUT" olddefconfig
if [ -n "$fresh" ]; then
missing=$(grep -E '^CONFIG_[A-Z0-9_]+=' "$ROOT/configs/busybox-minimal.config" | while read -r l; do grep -qx "$l" "$OUT/.config" || echo "$l"; done)
[ -z "$missing" ] || echo "options not in final config: $missing" >&2
fi
make -C "$KERNEL" O="$OUT" -j"$JOBS" bzImage
echo "image=$OUT/arch/x86/boot/bzImage"
