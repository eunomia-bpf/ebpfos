#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
KERNEL=${1:-"$ROOT/kernel"}
OUT=${2:-"$ROOT/.build/kernel-x86_64-target-tiny"}
INITRAMFS=${3:-"$ROOT/.build/target-tiny/initramfs.cpio.gz"}
JOBS=${JOBS:-$(nproc)}
SEED_OUT=${TARGET_TINY_SEED_OUT:-"$OUT-seed"}
SEED_FRAGMENT="$ROOT/configs/ebpfos-target-tiny-seed-x86_64.config"
DIAGNOSTIC_FRAGMENT="$ROOT/configs/ebpfos-target-tiny-kvm-diagnostic-x86_64.config"
LINEAGE_TOOL="$ROOT/tools/component-gen/target_tiny_lineage.py"
EXIT_HELPER_SOURCE="$ROOT/tests/component-call-execution/guest-debug-exit.c"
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
case "$SEED_OUT" in /*) ;; *) SEED_OUT="$ROOT/$SEED_OUT" ;; esac
case "$INITRAMFS" in /*) ;; *) INITRAMFS="$ROOT/$INITRAMFS" ;; esac

test -f "$KERNEL/Makefile"
test -f "$SEED_FRAGMENT"
test -f "$DIAGNOSTIC_FRAGMENT"
test -f "$LINEAGE_TOOL"
test -f "$EXIT_HELPER_SOURCE"
test -x "$BUSYBOX"
test ! -L "$OUT"
test ! -L "$SEED_OUT"
mkdir -p "$OUT" "$SEED_OUT" "$(dirname -- "$INITRAMFS")" \
	"$STAGE/bin" "$STAGE/proc" "$STAGE/sys" "$STAGE/dev"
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
	cp "$TARGET_TINY_RUNTIME_IMAGE/hardware-root.bpf.o" \
		"$STAGE/opt/target/runtime/hardware-root.bpf.o"
	cp "$TARGET_TINY_RUNTIME_IMAGE/syscall-root-a.bpf.o" \
		"$STAGE/opt/target/runtime/syscall-root-a.bpf.o"
	cp "$TARGET_TINY_RUNTIME_IMAGE/syscall-root-b.bpf.o" \
		"$STAGE/opt/target/runtime/syscall-root-b.bpf.o"
	cp "$TARGET_TINY_RUNTIME_IMAGE/irq-root-a.bpf.o" \
		"$STAGE/opt/target/runtime/irq-root-a.bpf.o"
	cp "$TARGET_TINY_RUNTIME_IMAGE/irq-root-b.bpf.o" \
		"$STAGE/opt/target/runtime/irq-root-b.bpf.o"
	cp "$TARGET_TINY_RUNTIME_IMAGE/process-root-a.bpf.o" \
		"$STAGE/opt/target/runtime/process-root-a.bpf.o"
	cp "$TARGET_TINY_RUNTIME_IMAGE/process-root-b.bpf.o" \
		"$STAGE/opt/target/runtime/process-root-b.bpf.o"
	cp "$TARGET_TINY_RUNTIME_IMAGE/device-root-a.bpf.o" \
		"$STAGE/opt/target/runtime/device-root-a.bpf.o"
	cp "$TARGET_TINY_RUNTIME_IMAGE/device-root-b.bpf.o" \
		"$STAGE/opt/target/runtime/device-root-b.bpf.o"
	cp "$TARGET_TINY_RUNTIME_IMAGE/runtime-root.json" \
		"$STAGE/opt/target/runtime/runtime-root.json"
	cp "$TARGET_TINY_RUNTIME_RUNNER" "$STAGE/bin/ebpfos-target-root-test"
fi
if [ -n "${SELFHOST_SUCCESSOR_RUNTIME:-}" ] ||
	[ -n "${SELFHOST_SUCCESSOR_DONOR_LOADER:-}" ] ||
	[ -n "${SELFHOST_SUCCESSOR_DONOR_CONTRACT:-}" ]; then
	test -d "${SELFHOST_SUCCESSOR_RUNTIME:?}"
	test -d "${SELFHOST_SUCCESSOR_DONOR_CONTRACT:?}"
	test -x "${SELFHOST_SUCCESSOR_DONOR_LOADER:?}"
	test -s "$SELFHOST_SUCCESSOR_DONOR_CONTRACT/root-publication-transaction.bin"
	mkdir -p "$STAGE/opt/ebpfos"
	cp "$SELFHOST_SUCCESSOR_RUNTIME/successor-runtime.bin" \
		"$STAGE/opt/ebpfos/successor-runtime.bin"
	if [ -s "$SELFHOST_SUCCESSOR_RUNTIME/component-package.json" ]; then
		cp "$SELFHOST_SUCCESSOR_RUNTIME/component-package.json" \
			"$STAGE/opt/ebpfos/component-package.json"
		component_members=0
		for component_member in \
			"$SELFHOST_SUCCESSOR_RUNTIME"/component-member-*.bpf.bin; do
			[ -s "$component_member" ] || continue
			cp "$component_member" "$STAGE/opt/ebpfos/"
			component_members=$((component_members + 1))
		done
		[ "$component_members" -gt 0 ] || {
			echo "successor component package has no members" >&2
			exit 2
		}
	fi
	cp "$SELFHOST_SUCCESSOR_DONOR_CONTRACT/root-publication-transaction.bin" \
		"$STAGE/opt/ebpfos/root-publication-transaction.bin"
	cp "$SELFHOST_SUCCESSOR_DONOR_LOADER" \
		"$STAGE/bin/ebpfos-selfhost-stage"
fi

make -C "$KERNEL" O="$SEED_OUT" ARCH=x86_64 tinyconfig
cp "$SEED_OUT/.config" "$SEED_OUT/tinyconfig.baseline"
"$KERNEL/scripts/kconfig/merge_config.sh" -m -O "$SEED_OUT" \
	"$SEED_OUT/.config" "$SEED_FRAGMENT"
make -C "$KERNEL" O="$SEED_OUT" ARCH=x86_64 olddefconfig
cp "$SEED_OUT/.config" "$SEED_OUT/ebpfos-seed.config"

for required in \
	CONFIG_BPF_SYSCALL=y CONFIG_BPF_JIT=y CONFIG_DEBUG_INFO_BTF=y \
	CONFIG_EBPFOS_RUNTIME_ROOT=y CONFIG_EBPFOS_KOPERATION=y; do
	grep -qx "$required" "$SEED_OUT/.config" || {
		echo "target tiny seed config lost $required" >&2
		exit 2
	}
done
if grep -qx 'CONFIG_EBPFOS=y' "$SEED_OUT/.config"; then
	echo "target seed must exclude donor EBPFOS control-plane objects" >&2
	exit 2
fi
make -C "$KERNEL" O="$SEED_OUT" ARCH=x86_64 -j"$JOBS" vmlinux

make -C "$KERNEL" O="$OUT" ARCH=x86_64 tinyconfig
cp "$OUT/.config" "$OUT/tinyconfig.baseline"
cmp -s "$SEED_OUT/tinyconfig.baseline" "$OUT/tinyconfig.baseline" || {
	echo "tinyconfig baseline is not reproducible across build directories" >&2
	exit 2
}
"$KERNEL/scripts/kconfig/merge_config.sh" -m -O "$OUT" \
	"$OUT/.config" "$SEED_FRAGMENT"
make -C "$KERNEL" O="$OUT" ARCH=x86_64 olddefconfig
cp "$OUT/.config" "$OUT/ebpfos-seed.config"
cmp -s "$SEED_OUT/ebpfos-seed.config" "$OUT/ebpfos-seed.config" || {
	echo "resolved seed config is not reproducible across build directories" >&2
	exit 2
}
"$KERNEL/scripts/kconfig/merge_config.sh" -m -O "$OUT" \
	"$OUT/.config" "$DIAGNOSTIC_FRAGMENT"
make -C "$KERNEL" O="$OUT" ARCH=x86_64 olddefconfig

for required in \
	CONFIG_X86_64=y CONFIG_SMP=y CONFIG_KVM_GUEST=y \
	CONFIG_BPF_SYSCALL=y CONFIG_BPF_JIT=y CONFIG_DEBUG_INFO_BTF=y \
	CONFIG_KALLSYMS=y \
	CONFIG_EBPFOS_RUNTIME_ROOT=y CONFIG_EBPFOS_KOPERATION=y \
	CONFIG_BLK_DEV_INITRD=y CONFIG_BINFMT_SCRIPT=y \
	CONFIG_SERIAL_8250_CONSOLE=y CONFIG_NET=y CONFIG_INET=y \
	CONFIG_VIRTIO_PCI=y CONFIG_VIRTIO_CONSOLE=y \
	CONFIG_X86_IOPL_IOPERM=y CONFIG_DEVPORT=y; do
	grep -qx "$required" "$OUT/.config" || {
		echo "target tiny config lost $required" >&2
		exit 2
	}
done
if grep -qx 'CONFIG_EBPFOS=y' "$OUT/.config"; then
	echo "target diagnostic must exclude donor EBPFOS control-plane objects" >&2
	exit 2
fi

make -C "$KERNEL" O="$OUT" ARCH=x86_64 -j"$JOBS" vmlinux

python3 "$LINEAGE_TOOL" --root "$ROOT" --kernel "$KERNEL" \
	--baseline "$SEED_OUT/tinyconfig.baseline" \
	--seed-fragment "$SEED_FRAGMENT" \
	--seed-config "$SEED_OUT/ebpfos-seed.config" \
	--diagnostic-fragment "$DIAGNOSTIC_FRAGMENT" \
	--diagnostic-config "$OUT/.config" \
	--seed-vmlinux "$SEED_OUT/vmlinux" \
	--runtime-object "$SEED_OUT/kernel/ebpfos/runtime_root.o" \
	--diagnostic-runtime-object "$OUT/kernel/ebpfos/runtime_root.o" \
	--output "$OUT/ebpfos-target-config-lineage.json"
mkdir -p "$STAGE/opt/target"
cp "$OUT/ebpfos-target-config-lineage.json" \
	"$STAGE/opt/target/config-lineage.json"
seed_objects=$(python3 -c 'import json,sys; print(",".join(item["object"].rsplit("/", 1)[-1] for item in json.load(open(sys.argv[1]))["seed_native_nucleus"]["objects"]))' "$OUT/ebpfos-target-config-lineage.json")
koperation_executor=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["seed_native_nucleus"]["koperation_executor"])' "$OUT/ebpfos-target-config-lineage.json")

cp "$BUSYBOX" "$STAGE/bin/busybox"
cc -O2 -static -Wall -Wextra -Werror "$EXIT_HELPER_SOURCE" \
	-o "$STAGE/bin/ebpfos-guest-debug-exit"
if [ -n "${SELFHOST_SUCCESSOR_RUNTIME:-}" ]; then
	cp "$ROOT/target/selfhost/init" "$STAGE/init"
else
	cp "$ROOT/target/tiny/init" "$STAGE/init"
fi
chmod 0755 "$STAGE/init" "$STAGE/bin/busybox" \
	"$STAGE/bin/ebpfos-guest-debug-exit"
ln -s busybox "$STAGE/bin/sh"
find "$STAGE" -exec touch -h -d '@0' {} +
(cd "$STAGE" && find . -print0 | LC_ALL=C sort -z | \
	cpio --null -o --format=newc --quiet --owner=0:0 --reproducible | \
	gzip -n -9 >"$INITRAMFS")

make -C "$KERNEL" O="$OUT" ARCH=x86_64 -j"$JOBS" bzImage
printf '%s\n' \
	"EBPFOS_TARGET_TINY_BUILD_PASS tinyconfig=$(sha256sum "$SEED_OUT/tinyconfig.baseline" | awk '{print $1}') seed_fragment=$(sha256sum "$SEED_FRAGMENT" | awk '{print $1}') seed_config=$(sha256sum "$SEED_OUT/ebpfos-seed.config" | awk '{print $1}') seed_vmlinux=$(sha256sum "$SEED_OUT/vmlinux" | awk '{print $1}') diagnostic_fragment=$(sha256sum "$DIAGNOSTIC_FRAGMENT" | awk '{print $1}') diagnostic_config=$(sha256sum "$OUT/.config" | awk '{print $1}') lineage=$(sha256sum "$OUT/ebpfos-target-config-lineage.json" | awk '{print $1}') vmlinux=$(sha256sum "$OUT/vmlinux" | awk '{print $1}') bzImage=$(sha256sum "$OUT/arch/x86/boot/bzImage" | awk '{print $1}') initramfs=$(sha256sum "$INITRAMFS" | awk '{print $1}') seed_objects=$seed_objects koperation_executor=$koperation_executor native_boot=DIAGNOSTIC_ONLY"
