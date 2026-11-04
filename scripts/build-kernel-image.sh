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
. "$ROOT/tools/aot/kernel_config.sh"
kernel_config x86_64_defconfig "$ROOT/configs/ebpfos.config" "$ROOT/configs/kvm-minimal.config"
make -C "$KERNEL" O="$OUT" -j"$JOBS" bzImage vmlinux
echo "image=$OUT/arch/x86/boot/bzImage vmlinux=$OUT/vmlinux"
