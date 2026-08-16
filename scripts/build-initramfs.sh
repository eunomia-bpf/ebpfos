#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
OUT=${1:-"$ROOT/.build/initramfs.cpio.gz"}
STAGE="$ROOT/.build/initramfs-root"
BPF_DIR=${EBPFOS_BPF_DIR:-"$ROOT/.build/bpf-native"}
BUSYBOX=${BUSYBOX:-}
if [ -z "$BUSYBOX" ]; then
	BUSYBOX=$(command -v busybox || true)
fi
if [ -z "$BUSYBOX" ] || [ ! -x "$BUSYBOX" ]; then
	echo "static BusyBox unavailable: set BUSYBOX to an executable static binary" >&2
	exit 2
fi
command -v readelf >/dev/null || {
	echo "readelf unavailable: cannot prove BusyBox is static" >&2
	exit 2
}
if readelf -l "$BUSYBOX" | grep -q 'Requesting program interpreter'; then
	echo "BusyBox must be static for the initramfs: $BUSYBOX" >&2
	exit 2
fi
BUSYBOX_SHA256=$(sha256sum "$BUSYBOX" | cut -d ' ' -f 1)
BUSYBOX_EXPECTED_SHA256=${BUSYBOX_EXPECTED_SHA256:-dbac288c29ba568459550a2da9e7ae0ded6b1fc728ee9fad3044c44e62d6ac14}
if [ "$BUSYBOX_SHA256" != "$BUSYBOX_EXPECTED_SHA256" ]; then
	echo "BusyBox provenance mismatch: got $BUSYBOX_SHA256 expected $BUSYBOX_EXPECTED_SHA256" >&2
	exit 2
fi
rm -rf "$STAGE"
mkdir -p "$STAGE/bin" "$STAGE/dev" "$STAGE/proc" "$STAGE/sys" "$STAGE/tmp" "$STAGE/opt/components" "$(dirname "$OUT")"
${CC:-cc} -static -Os -s "$ROOT/initramfs/init.c" -o "$STAGE/init"
${CC:-cc} -static -Os -s -D_GNU_SOURCE -D_POSIX_C_SOURCE=200809L -I"$ROOT/kernel-module" "$ROOT/cmd/ebpfosctl.c" -o "$STAGE/bin/ebpfosctl"
${CC:-cc} -static -Os -s -D_GNU_SOURCE -D_POSIX_C_SOURCE=200809L -I"$ROOT/kernel-module" \
	"$ROOT/cmd/ebpfos-load.c" "$ROOT/cmd/ebpfos-elf.c" \
	-o "$STAGE/bin/ebpfos-load"
${CC:-cc} -static -Os -s -D_GNU_SOURCE -D_POSIX_C_SOURCE=200809L -I"$ROOT/kernel-module" \
	"$ROOT/cmd/ebpfos-stateful-test.c" "$ROOT/cmd/ebpfos-elf.c" \
	-o "$STAGE/bin/ebpfos-stateful-test"
${CC:-cc} -static -Os -s "$ROOT/cmd/posix-cell-workload.c" \
	-o "$STAGE/bin/posix-cell-workload"
${CC:-cc} -static -Os -s -D_GNU_SOURCE -D_POSIX_C_SOURCE=200809L \
	-I"$ROOT/kernel-module" \
	"$ROOT/cmd/ebpfos-file-smoke.c" -o "$STAGE/bin/ebpfos-file-smoke"
${CC:-cc} -static -Os -s -D_GNU_SOURCE -D_POSIX_C_SOURCE=200809L \
	-I"$ROOT/kernel-module" \
	"$ROOT/cmd/ebpfos-provider-verifier-test.c" \
	-o "$STAGE/bin/ebpfos-provider-verifier-test"
${CC:-cc} -static -Os -s -D_GNU_SOURCE -D_POSIX_C_SOURCE=200809L \
	-I"$ROOT/kernel-module" \
	"$ROOT/cmd/ebpfos-file-migration-test.c" "$ROOT/cmd/ebpfos-elf.c" \
	-o "$STAGE/bin/ebpfos-file-migration-test"
${CC:-cc} -static -Os -s -Wall -Wextra -Werror \
	-D_GNU_SOURCE -D_POSIX_C_SOURCE=200809L -I"$ROOT/kernel-module" \
	"-DEBPFOS_BUSYBOX_SHA256=\"$BUSYBOX_SHA256\"" \
	"$ROOT/cmd/ebpfos-file-streaming-test.c" "$ROOT/cmd/ebpfos-elf.c" \
	-o "$STAGE/bin/ebpfos-file-streaming-test"
${CC:-cc} -static -Os -s -D_GNU_SOURCE -D_POSIX_C_SOURCE=200809L \
	-I"$ROOT/kernel-module" \
	"$ROOT/cmd/ebpfos-file-refinement-test.c" "$ROOT/cmd/ebpfos-elf.c" \
	-o "$STAGE/bin/ebpfos-file-refinement-test"
cp "$BUSYBOX" "$STAGE/bin/busybox"
printf 'stock BusyBox: path=%s sha256=%s\n' "$BUSYBOX" "$BUSYBOX_SHA256"
for name in syscall test_override filesystem test_deny_len6 scheduler memory block network security driver lifecycle cell_v1 cell_v2 cell_fault file_v1 file_v2 file_v2_fault file_lossy; do test -f "$BPF_DIR/$name.bpf.o" || { echo "missing native BPF object: $BPF_DIR/$name.bpf.o" >&2; exit 2; }; cp "$BPF_DIR/$name.bpf.o" "$STAGE/opt/components/"; done
( cd "$STAGE"; find . -print0 | sort -z | cpio --null -o --format=newc 2>/dev/null | gzip -9n ) > "$OUT"
printf '%s\n' "$OUT"
