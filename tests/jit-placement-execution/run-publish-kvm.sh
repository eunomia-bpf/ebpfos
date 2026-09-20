#!/bin/sh
# SPDX-License-Identifier: MIT
#
# The integration seam end to end: the compiler service verifies and JITs the
# canonical program in this boot, hands the runtime its own export, and the
# runtime places it, installs its fault fixups at the new address, enters it and
# returns. The kernel needs CONFIG_EBPFOS_JIT_PLACE; no native bytes cross into
# it, because the export is only authenticated against the image it already has.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
KERNEL_OUT=${1:?kernel output required}
COMPILER=${2:?upstream JIT compiler required}
REQUEST_DIR=${3:?upstream JIT request directory required}
RESULT=${4:?new result directory required}
EXPECT_RETVAL=${5:-1}
REPEAT=${6:-1}
BUSYBOX=${BUSYBOX:-/usr/bin/busybox}
KVM_MEMORY=${EBPFOS_KVM_MEMORY:-2048M}
case "$KVM_MEMORY" in
	*[!0-9KkMmGgTt]*|''|*[KkMmGgTt]*[KkMmGgTt]*|[KkMmGgTt]*)
		echo "invalid EBPFOS_KVM_MEMORY: $KVM_MEMORY" >&2
		exit 2
		;;
esac
STAGE=$(mktemp -d)
trap 'rm -rf -- "$STAGE"' EXIT HUP INT TERM
test -c /dev/kvm
test ! -e "$RESULT"
# A request names kernel symbols by BTF id, and those ids belong to one
# vmlinux.  A request carrying another kernel's ids cannot be loaded, let alone
# placed, so resolve every name it carries against the kernel about to boot
# rather than spending a four-vCPU run to be told.  Set
# EBPFOS_IDENTITY_AUDIT=off for a run whose point IS the refusal.
if [ "${EBPFOS_IDENTITY_AUDIT:-on}" = off ]; then
	echo "identity audit off by request" >&2
else
	python3 "$ROOT/tests/jit-placement-execution/audit_request_identity.py" \
		"$REQUEST_DIR/upstream-jit-request.bin" "$KERNEL_OUT/vmlinux"
fi
mkdir -p "$RESULT" "$STAGE/root/bin" "$STAGE/root/dev" "$STAGE/root/tmp" \
	"$STAGE/root/opt/ebpfos"
cp "$BUSYBOX" "$STAGE/root/bin/busybox"
cp "$COMPILER" "$STAGE/root/bin/ebpfos-upstream-jit-compiler"
cp "$REQUEST_DIR/upstream-jit-request.bin" "$STAGE/root/opt/ebpfos/"
printf '%s\n' '#!/bin/busybox sh' \
	'/bin/busybox mount -t devtmpfs devtmpfs /dev' \
	"/bin/ebpfos-upstream-jit-compiler /opt/ebpfos/upstream-jit-request.bin /tmp/artifact.bin --publish $REPEAT" \
	'echo compiler_exit=$?' \
	'/bin/busybox sync' '/bin/busybox sleep 1' \
	'/bin/busybox reboot -f' > "$STAGE/root/init"
chmod +x "$STAGE/root/init"
(cd "$STAGE/root" && find . -print0 | LC_ALL=C sort -z | \
	cpio --null -o --format=newc --quiet --owner=0:0) > "$STAGE/initramfs.cpio"
printf '%s\n' "qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m $KVM_MEMORY -kernel $KERNEL_OUT/arch/x86/boot/bzImage -initrd initramfs.cpio -append 'console=ttyS0,115200 panic=-1 rdinit=/init' -nographic -no-reboot" > "$RESULT/command.txt"
sha256sum "$COMPILER" "$REQUEST_DIR/upstream-jit-request.bin" \
	"$KERNEL_OUT/arch/x86/boot/bzImage" "$KERNEL_OUT/.config" > "$RESULT/identity.txt"
timeout 600 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m "$KVM_MEMORY" \
	-kernel "$KERNEL_OUT/arch/x86/boot/bzImage" -initrd "$STAGE/initramfs.cpio" \
	-append 'console=ttyS0,115200 panic=-1 rdinit=/init' -nographic -no-reboot \
	> "$RESULT/stdout.txt" 2> "$RESULT/stderr.txt"
grep -q '^compiler_exit=0' "$RESULT/stdout.txt"
# a placement that breaks the machine must not look like a pass
! grep -qE '^(Oops|BUG:|general protection fault)' "$RESULT/stdout.txt"
test "$(grep -c 'EBPFOS_UPSTREAM_JIT_PUBLISH_PASS' "$RESULT/stdout.txt")" -eq "$REPEAT"
# The guest console interleaves kernel messages with this line, so the fields
# are checked individually rather than as one contiguous string.
grep -q 'EBPFOS_UPSTREAM_JIT_PUBLISH_PASS authenticated=1' "$RESULT/stdout.txt"
# the program returns what the arena held plus one, so a placed run that says
# nothing about its input would not produce this
# "any" is for a program whose return value is not known in advance, which is
# the case the first time a real successor request is placed.
if [ "$EXPECT_RETVAL" != any ]; then
	grep -qE "retval=$EXPECT_RETVAL([^0-9]|\$)" "$RESULT/stdout.txt"
fi
