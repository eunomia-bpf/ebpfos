#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
KERNEL=${1:-"$ROOT/kernel"}
OUT=${2:-"$ROOT/.build/kernel-x86_64-selfhost-successor"}
JOBS=${JOBS:-$(nproc)}
FRAGMENT="$ROOT/configs/ebpfos-selfhost-successor-x86_64.config"
export KBUILD_BUILD_TIMESTAMP="${KBUILD_BUILD_TIMESTAMP:-1970-01-01}"
export KBUILD_BUILD_USER="${KBUILD_BUILD_USER:-ebpfos}"
export KBUILD_BUILD_HOST="${KBUILD_BUILD_HOST:-selfhost-successor}"
export KBUILD_BUILD_VERSION="${KBUILD_BUILD_VERSION:-1}"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-0}"

case "$KERNEL" in /*) ;; *) KERNEL="$ROOT/$KERNEL" ;; esac
case "$OUT" in /*) ;; *) OUT="$ROOT/$OUT" ;; esac
case "$OUT" in "$ROOT/.build/"*) ;; *)
	echo "selfhost successor output must stay under $ROOT/.build" >&2
	exit 2
	;;
esac
test -f "$KERNEL/Makefile"
test -f "$FRAGMENT"
test ! -L "$OUT"
mkdir -p "$OUT"

make -C "$KERNEL" O="$OUT" ARCH=x86_64 LLVM=1 tinyconfig
cp "$OUT/.config" "$OUT/tinyconfig.baseline"
"$KERNEL/scripts/kconfig/merge_config.sh" -m -O "$OUT" \
	"$OUT/.config" "$FRAGMENT"
make -C "$KERNEL" O="$OUT" ARCH=x86_64 LLVM=1 olddefconfig

for required in \
	CONFIG_X86_64=y CONFIG_SMP=y CONFIG_NR_CPUS=4 \
	CONFIG_MULTIUSER=y CONFIG_PRINTK=y CONFIG_BLK_DEV_INITRD=y \
	CONFIG_BINFMT_ELF=y CONFIG_DEVTMPFS=y CONFIG_TTY=y \
	CONFIG_SERIAL_8250=y CONFIG_SERIAL_8250_CONSOLE=y \
	CONFIG_EXPERT=y CONFIG_PROCESSOR_SELECT=y \
	CONFIG_CPU_SUP_INTEL=y CONFIG_RD_GZIP=y \
	CONFIG_DEBUG_INFO=y CONFIG_DEBUG_INFO_DWARF4=y \
	CONFIG_EBPFOS_JIT_FAULT_REGIONS=y; do
	grep -qx "$required" "$OUT/.config" || {
		echo "selfhost successor config lost $required" >&2
		exit 2
	}
done
for forbidden in CONFIG_BPF_SYSCALL=y CONFIG_MODULES=y CONFIG_NET=y \
	CONFIG_HYPERVISOR_GUEST=y CONFIG_ACPI=y CONFIG_PCI=y \
	CONFIG_EBPFOS=y CONFIG_EBPFOS_RUNTIME_ROOT=y \
	CONFIG_EBPFOS_KOPERATION=y CONFIG_CPU_SUP_AMD=y \
	CONFIG_CPU_SUP_HYGON=y CONFIG_CPU_SUP_CENTAUR=y \
	CONFIG_CPU_SUP_ZHAOXIN=y CONFIG_VT=y CONFIG_RD_BZIP2=y \
	CONFIG_RD_LZMA=y CONFIG_RD_XZ=y CONFIG_RD_LZO=y \
	CONFIG_RD_LZ4=y CONFIG_RD_ZSTD=y \
	CONFIG_CRYPTO_LIB_SHA256_ARCH=y; do
	if grep -qx "$forbidden" "$OUT/.config"; then
		echo "selfhost successor config retained donor implementation $forbidden" >&2
		exit 2
	fi
done

make -C "$KERNEL" O="$OUT" ARCH=x86_64 LLVM=1 -j"$JOBS" vmlinux
test -s "$OUT/vmlinux"
test -s "$OUT/vmlinux.a"
printf '%s\n' \
	"EBPFOS_SELFHOST_SUCCESSOR_KBUILD_PASS tinyconfig=$(sha256sum "$OUT/tinyconfig.baseline" | awk '{print $1}') fragment=$(sha256sum "$FRAGMENT" | awk '{print $1}') config=$(sha256sum "$OUT/.config" | awk '{print $1}') vmlinux=$(sha256sum "$OUT/vmlinux" | awk '{print $1}') archive=$(sha256sum "$OUT/vmlinux.a" | awk '{print $1}') compiler=clang-llvm donor_linux_bpf=absent runtime_claim=none"
