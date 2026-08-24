#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
KERNEL=${1:-"$ROOT/kernel"}
OUT=${2:-"$ROOT/.build/kernel-x86_64-target-tiny"}
INITRAMFS=${3:-"$ROOT/.build/target-tiny/initramfs.cpio.gz"}
JOBS=${JOBS:-$(nproc)}
FRAGMENT="$ROOT/configs/ebpfos-target-tiny-x86_64.config"
BUSYBOX=${BUSYBOX:-/usr/bin/busybox}
export KBUILD_BUILD_TIMESTAMP="${KBUILD_BUILD_TIMESTAMP:-1970-01-01}"
export KBUILD_BUILD_USER="${KBUILD_BUILD_USER:-ebpfos}"
export KBUILD_BUILD_HOST="${KBUILD_BUILD_HOST:-target-tiny}"
export KBUILD_BUILD_VERSION="${KBUILD_BUILD_VERSION:-1}"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-0}"
STAGE=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-target-tiny.XXXXXX")
trap 'rm -rf -- "$STAGE"' EXIT HUP INT TERM

case "$KERNEL" in /*) ;; *) KERNEL="$ROOT/$KERNEL" ;; esac
case "$OUT" in /*) ;; *) OUT="$ROOT/$OUT" ;; esac
case "$INITRAMFS" in /*) ;; *) INITRAMFS="$ROOT/$INITRAMFS" ;; esac

test -f "$KERNEL/Makefile"
test -f "$FRAGMENT"
test -x "$BUSYBOX"
test ! -L "$OUT"
mkdir -p "$OUT" "$(dirname -- "$INITRAMFS")" "$STAGE/bin" "$STAGE/proc" "$STAGE/sys" "$STAGE/dev"
if [ -n "${TARGET_TINY_SOURCE_OBJECT:-}" ] ||
	[ -n "${TARGET_TINY_SOURCE_RUNNER:-}" ]; then
	test -s "${TARGET_TINY_SOURCE_OBJECT:?}"
	test -x "${TARGET_TINY_SOURCE_RUNNER:?}"
	mkdir -p "$STAGE/opt/target"
	cp "$TARGET_TINY_SOURCE_OBJECT" "$STAGE/opt/target/source-component.bpf.o"
	cp "$TARGET_TINY_SOURCE_RUNNER" "$STAGE/bin/ebpfos-target-source-test"
fi
if [ -n "${TARGET_TINY_RUNTIME_IMAGE:-}" ] ||
	[ -n "${TARGET_TINY_RUNTIME_RUNNER:-}" ]; then
	test -d "${TARGET_TINY_RUNTIME_IMAGE:?}"
	test -x "${TARGET_TINY_RUNTIME_RUNNER:?}"
	mkdir -p "$STAGE/opt/target/runtime"
	cp "$TARGET_TINY_RUNTIME_IMAGE/source-component-a.bpf.o" \
		"$STAGE/opt/target/runtime/source-component-a.bpf.o"
	cp "$TARGET_TINY_RUNTIME_IMAGE/source-component-b.bpf.o" \
		"$STAGE/opt/target/runtime/source-component-b.bpf.o"
	cp "$TARGET_TINY_RUNTIME_IMAGE/runtime-root.json" \
		"$STAGE/opt/target/runtime/runtime-root.json"
	cp "$TARGET_TINY_RUNTIME_RUNNER" "$STAGE/bin/ebpfos-target-root-test"
fi

make -C "$KERNEL" O="$OUT" ARCH=x86_64 tinyconfig
"$KERNEL/scripts/kconfig/merge_config.sh" -m -O "$OUT" \
	"$OUT/.config" "$FRAGMENT"
make -C "$KERNEL" O="$OUT" ARCH=x86_64 olddefconfig

for required in \
	CONFIG_X86_64=y CONFIG_SMP=y CONFIG_KVM_GUEST=y \
	CONFIG_BPF_SYSCALL=y CONFIG_BPF_JIT=y CONFIG_DEBUG_INFO_BTF=y \
	CONFIG_EBPFOS_RUNTIME_ROOT=y \
	CONFIG_BLK_DEV_INITRD=y CONFIG_BINFMT_SCRIPT=y \
	CONFIG_SERIAL_8250_CONSOLE=y CONFIG_NET=y CONFIG_INET=y \
	CONFIG_VIRTIO_PCI=y CONFIG_VIRTIO_CONSOLE=y; do
	grep -qx "$required" "$OUT/.config" || {
		echo "target tiny config lost $required" >&2
		exit 2
	}
done
if grep -qx 'CONFIG_EBPFOS=y' "$OUT/.config" ||
	! grep -qx 'CONFIG_EBPFOS_RUNTIME_ROOT=y' "$OUT/.config"; then
	echo "target must contain only the minimal runtime-root substrate" >&2
	exit 2
fi

cp "$BUSYBOX" "$STAGE/bin/busybox"
cp "$ROOT/target/tiny/init" "$STAGE/init"
chmod 0755 "$STAGE/init" "$STAGE/bin/busybox"
ln -s busybox "$STAGE/bin/sh"
find "$STAGE" -exec touch -h -d '@0' {} +
(cd "$STAGE" && find . -print0 | LC_ALL=C sort -z | \
	cpio --null -o --format=newc --quiet --owner=0:0 --reproducible | \
	gzip -n -9 >"$INITRAMFS")

make -C "$KERNEL" O="$OUT" ARCH=x86_64 -j"$JOBS" bzImage vmlinux
printf '%s\n' \
	"EBPFOS_TARGET_TINY_BUILD_PASS config=$(sha256sum "$OUT/.config" | awk '{print $1}') vmlinux=$(sha256sum "$OUT/vmlinux" | awk '{print $1}') bzImage=$(sha256sum "$OUT/arch/x86/boot/bzImage" | awk '{print $1}') initramfs=$(sha256sum "$INITRAMFS" | awk '{print $1}') native_boot=DIAGNOSTIC_ONLY"
