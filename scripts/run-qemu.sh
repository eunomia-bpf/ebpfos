#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
KERNEL=${1:-"$ROOT/kernel"}; INITRD=${2:-"$ROOT/.build/initramfs.cpio.gz"}; MODE=${3:-kvm}
RESULTS=${RESULTS:-"$ROOT/results"}; RUN_ID=${RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)}
KERNEL_OUT="$ROOT/.build/kernel-x86_64"; IMAGE="$KERNEL_OUT/arch/x86/boot/bzImage"
QEMU=${QEMU:-qemu-system-x86_64}
VCPUS=${VCPUS:-1}
case "$VCPUS" in *[!0-9]*|'') echo "invalid VCPUS: $VCPUS" >&2; exit 2 ;; esac
[ "$VCPUS" -gt 0 ] || { echo "VCPUS must be positive" >&2; exit 2; }
case "$MODE" in
	kvm) set -- -enable-kvm -cpu host ;;
	tcg) set -- -accel tcg ;;
	*) echo "unsupported QEMU mode: $MODE" >&2; exit 2 ;;
esac
COMMAND_TEXT="$QEMU $* -nographic -no-reboot -smp $VCPUS -m 512M -kernel $IMAGE -initrd $INITRD -append 'console=ttyS0 panic=-1 init=/init'"
. "$ROOT/scripts/result-lib.sh"; result_begin
if ! command -v "$QEMU" >/dev/null; then result_finish blocked 2 "qemu unavailable"; exit 2; fi
if [ "$MODE" = kvm ] && { [ ! -r /dev/kvm ] || [ ! -w /dev/kvm ]; }; then result_finish blocked 2 "KVM unavailable"; exit 2; fi
if [ ! -f "$IMAGE" ]; then result_finish blocked 2 "kernel image not built"; exit 2; fi
set +e
timeout 120 "$QEMU" "$@" -nographic -no-reboot -smp "$VCPUS" -m 512M -kernel "$IMAGE" -initrd "$INITRD" -append 'console=ttyS0 panic=-1 init=/init' >"$RESULT_DIR/stdout.log" 2>"$RESULT_DIR/stderr.log"
code=$?
set -e
cat "$RESULT_DIR/stdout.log"
fatal_reason=
if grep -Eq '^(\[[[:space:]]*[0-9]+\.[0-9]+[[:space:]]*\][[:space:]]*)?(BUG:|kernel BUG at )' "$RESULT_DIR/stdout.log"; then
	fatal_reason="kernel BUG"
elif grep -Eq '^(\[[[:space:]]*[0-9]+\.[0-9]+[[:space:]]*\][[:space:]]*)?Oops:' "$RESULT_DIR/stdout.log"; then
	fatal_reason="kernel Oops"
elif grep -Eq '^(\[[[:space:]]*[0-9]+\.[0-9]+[[:space:]]*\][[:space:]]*)?Kernel panic([ :-]|$)' "$RESULT_DIR/stdout.log"; then
	fatal_reason="kernel panic"
elif grep -Eq '^(\[[[:space:]]*[0-9]+\.[0-9]+[[:space:]]*\][[:space:]]*WARNING:|WARNING: CPU:)' "$RESULT_DIR/stdout.log"; then
	fatal_reason="kernel WARNING"
fi
if [ -n "$fatal_reason" ]; then
	result_finish failed "$code" "fatal guest log: $fatal_reason"
	exit 1
fi
if [ "$code" -ne 0 ]; then
	if [ "$code" -eq 124 ]; then
		result_finish failed "$code" "qemu timeout"
	else
		result_finish failed "$code" "qemu exited with code $code"
	fi
	exit 1
fi
if ! grep -q 'Hypervisor detected: KVM' "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "KVM marker absent"
	exit 1
fi
if ! grep -q EBPFOS_STATEFUL_SLICE_PASS "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "stateful slice marker absent"
	exit 1
fi
if ! grep -q EBPFOS_TEST_PASS "$RESULT_DIR/stdout.log"; then
	result_finish failed "$code" "aggregate pass marker absent"
	exit 1
fi
result_finish completed "$code"
