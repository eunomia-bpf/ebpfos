#!/bin/sh
# SPDX-License-Identifier: MIT
# Build the eBPFOS KVM kernel: x86_64 defconfig + configs/ebpfos.config +
# configs/kvm-minimal.config (+ $EXTRA_CONFIG fragments).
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
if [ ! -f "$OUT/.config" ]; then
 make -C "$KERNEL" O="$OUT" x86_64_defconfig
 "$KERNEL/scripts/kconfig/merge_config.sh" -m -O "$OUT" "$OUT/.config" \
  "$ROOT/configs/ebpfos.config" "$ROOT/configs/kvm-minimal.config" ${EXTRA_CONFIG:-}
elif [ -n "${EXTRA_CONFIG:-}" ]; then
 "$KERNEL/scripts/kconfig/merge_config.sh" -m -O "$OUT" "$OUT/.config" ${EXTRA_CONFIG}
fi
make -C "$KERNEL" O="$OUT" olddefconfig
make -C "$KERNEL" O="$OUT" -j"$JOBS" bzImage vmlinux
echo "image=$OUT/arch/x86/boot/bzImage vmlinux=$OUT/vmlinux"
