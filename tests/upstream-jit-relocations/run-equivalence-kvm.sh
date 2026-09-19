#!/bin/sh
# SPDX-License-Identifier: MIT
#
# Does the placement reproduce what the kernel's own JIT would have emitted at
# the target address? One boot compiles the same request twice, so the two
# programs differ only in where they landed: every absolute operand resolves to
# the same address, and every displacement must differ by exactly the move.
# Placing the first artifact at the second's address and rebinding it must then
# reproduce the second artifact's bytes exactly.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
KERNEL_OUT=${1:?compiler kernel output required}
COMPILER=${2:?upstream JIT compiler required}
REQUEST_DIR=${3:?upstream JIT request directory required}
RESULT_DIR=${4:?result directory required}
BUSYBOX=${BUSYBOX:-/usr/bin/busybox}
STAGE=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-jit-equivalence.XXXXXX")
trap 'rm -rf -- "$STAGE"' EXIT HUP INT TERM
test -c /dev/kvm
test -s "$KERNEL_OUT/arch/x86/boot/bzImage"
test ! -e "$RESULT_DIR"
mkdir -p "$STAGE/root/bin" "$STAGE/root/opt/ebpfos" "$STAGE/root/tmp" "$RESULT_DIR"
cp "$BUSYBOX" "$STAGE/root/bin/busybox"
cp "$COMPILER" "$STAGE/root/bin/ebpfos-upstream-jit-compiler"
cp "$REQUEST_DIR/upstream-jit-request.bin" "$STAGE/root/opt/ebpfos/"
cat >"$STAGE/root/init" <<'INIT'
#!/bin/busybox sh
for pass in 1 2; do
	artifact=/tmp/artifact-$pass.bin
	if /bin/ebpfos-upstream-jit-compiler \
		/opt/ebpfos/upstream-jit-request.bin "$artifact"; then
		set -- $(/bin/busybox sha256sum "$artifact")
		echo "EBPFOS_JIT_EQUIVALENCE_ARTIFACT_BEGIN pass=$pass sha256=$1"
		/bin/busybox base64 "$artifact"
		echo EBPFOS_JIT_EQUIVALENCE_ARTIFACT_END
	else
		echo "EBPFOS_JIT_EQUIVALENCE_GUEST_FAIL pass=$pass exit=$?"
	fi
done
echo EBPFOS_JIT_EQUIVALENCE_GUEST_DONE
/bin/busybox sync
/bin/busybox reboot -f
while :; do :; done
INIT
chmod 0755 "$STAGE/root/init" "$STAGE/root/bin/busybox" \
	"$STAGE/root/bin/ebpfos-upstream-jit-compiler"
(cd "$STAGE/root" && find . -print0 | LC_ALL=C sort -z | \
	cpio --null -o --format=newc --quiet --owner=0:0) >"$STAGE/initramfs.cpio"
printf '%s\n' "qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 2048M -kernel $KERNEL_OUT/arch/x86/boot/bzImage -initrd initramfs.cpio -append 'console=ttyS0 panic=-1 rdinit=/init' -nographic -no-reboot" >"$RESULT_DIR/command.txt"
sha256sum "$KERNEL_OUT/arch/x86/boot/bzImage" "$COMPILER" \
	"$REQUEST_DIR/upstream-jit-request.bin" >"$RESULT_DIR/identity.txt"
timeout 300 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 2048M \
	-kernel "$KERNEL_OUT/arch/x86/boot/bzImage" -initrd "$STAGE/initramfs.cpio" \
	-append 'console=ttyS0 panic=-1 rdinit=/init' -nographic -no-reboot \
	>"$RESULT_DIR/stdout.log" 2>"$RESULT_DIR/stderr.log"
tr -d '\r' <"$RESULT_DIR/stdout.log" >"$STAGE/clean.log"
for pass in 1 2; do
	sed -n "/^EBPFOS_JIT_EQUIVALENCE_ARTIFACT_BEGIN pass=$pass /,/^EBPFOS_JIT_EQUIVALENCE_ARTIFACT_END$/p" \
		"$STAGE/clean.log" | sed '1d;$d' | base64 -d \
		>"$RESULT_DIR/artifact-$pass.bin"
	test -s "$RESULT_DIR/artifact-$pass.bin"
done
python3 "$ROOT/tests/upstream-jit-relocations/check_equivalence.py" \
	--result "$RESULT_DIR" --request "$REQUEST_DIR/upstream-jit-request.bin" \
	--kernel "$ROOT/kernel"
