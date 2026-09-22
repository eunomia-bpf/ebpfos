#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
KERNEL=${1:-"$ROOT/kernel"}
OUT=${2:-"$ROOT/.build/kernel-x86_64-selfhost-compiler"}
JOBS=${JOBS:-$(nproc)}
BPFTOOL=${BPFTOOL:-"$ROOT/kernel/tools/bpf/bpftool/bpftool"}
FRAGMENT="$ROOT/configs/ebpfos-target-tiny-seed-x86_64.config"
KVM_FRAGMENT="$ROOT/configs/ebpfos-upstream-jit-compiler-kvm-x86_64.config"
export KBUILD_BUILD_TIMESTAMP="${KBUILD_BUILD_TIMESTAMP:-1970-01-01}"
export KBUILD_BUILD_USER="${KBUILD_BUILD_USER:-ebpfos}"
export KBUILD_BUILD_HOST="${KBUILD_BUILD_HOST:-selfhost-compiler}"
export KBUILD_BUILD_VERSION="${KBUILD_BUILD_VERSION:-1}"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-0}"

case "$KERNEL" in /*) ;; *) KERNEL="$ROOT/$KERNEL" ;; esac
case "$OUT" in /*) ;; *) OUT="$ROOT/$OUT" ;; esac
case "$OUT" in "$ROOT/.build/"*) ;; *)
	echo "selfhost compiler output must stay under $ROOT/.build" >&2
	exit 2
	;;
esac
test -f "$KERNEL/Makefile"
test -f "$FRAGMENT"
test -f "$KVM_FRAGMENT"
test -x "$BPFTOOL"
test ! -L "$OUT"
mkdir -p "$OUT"

make -C "$KERNEL" O="$OUT" ARCH=x86_64 tinyconfig
cp "$OUT/.config" "$OUT/tinyconfig.baseline"
"$KERNEL/scripts/kconfig/merge_config.sh" -m -O "$OUT" \
	"$OUT/.config" "$FRAGMENT" "$KVM_FRAGMENT"
make -C "$KERNEL" O="$OUT" ARCH=x86_64 olddefconfig

for required in \
	CONFIG_X86_64=y CONFIG_SMP=y CONFIG_NR_CPUS=4 \
	CONFIG_KVM_GUEST=y CONFIG_BPF_SYSCALL=y CONFIG_BPF_JIT=y \
	CONFIG_BPF_JIT_ALWAYS_ON=y CONFIG_DEBUG_INFO_BTF=y \
	CONFIG_EBPFOS_RUNTIME_ROOT=y CONFIG_EBPFOS_KOPERATION=y \
	CONFIG_BLK_DEV_INITRD=y CONFIG_BINFMT_ELF=y CONFIG_BINFMT_SCRIPT=y \
	CONFIG_SERIAL_8250_CONSOLE=y CONFIG_X86_IOPL_IOPERM=y \
	CONFIG_DEVPORT=y; do
	grep -qx "$required" "$OUT/.config" || {
		echo "selfhost compiler config lost $required" >&2
		exit 2
	}
done
if grep -qx 'CONFIG_EBPFOS=y' "$OUT/.config"; then
	echo "selfhost compiler must exclude donor EBPFOS control-plane objects" >&2
	exit 2
fi

make -C "$KERNEL" O="$OUT" ARCH=x86_64 -j"$JOBS" vmlinux bzImage
test -s "$OUT/vmlinux"
test -s "$OUT/arch/x86/boot/bzImage"
"$BPFTOOL" btf dump file "$OUT/vmlinux" format raw >/dev/null
for symbol in bpf_rdonly_cast bpf_ebpfos_kprog_terminal_effect; do
	count=$("$BPFTOOL" btf dump file "$OUT/vmlinux" format raw | awk \
		-v name="$symbol" \
		'$2 == "FUNC" && $3 == "\047" name "\047" { count++ } END { print count + 0 }')
	if [ "$count" -ne 1 ]; then
		echo "selfhost compiler BTF lacks one $symbol identity" >&2
		exit 2
	fi
done
printf '%s\n' \
	"EBPFOS_SELFHOST_COMPILER_KERNEL_PASS config=$(sha256sum "$OUT/.config" | awk '{print $1}') vmlinux=$(sha256sum "$OUT/vmlinux" | awk '{print $1}') bzImage=$(sha256sum "$OUT/arch/x86/boot/bzImage" | awk '{print $1}') cpus=4 verifier=upstream-linux jit=upstream-linux-x86_64 btf=present donor_control_plane=absent"
