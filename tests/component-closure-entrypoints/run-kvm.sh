#!/bin/sh
# SPDX-License-Identifier: MIT
#
# Real-KVM proof for one logical component with several entrypoints:
#
#   default   each entrypoint is loaded as its own independently admitted
#             program that retains its own BPF-to-BPF subprogram closure, and
#             typed calls route by method id to the entrypoint serving them;
#   package   every entrypoint of the package is prepared together, bound to
#             the manifest, published with one atomic epoch switch, and a
#             failing stage retains the old epoch and closes every prepared FD.
#
# Both modes use the pinned kernel's real verifier and x86_64 JIT.
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:?kernel output directory required}
mode=${2:-default}
work=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-closure-kvm.XXXXXX")
trap '[ ! -e "$work" ] || find "$work" -depth -delete' EXIT HUP INT TERM

clang -target bpf -D__TARGET_ARCH_x86 -O2 -g -Wall -Wextra -Werror \
	-c "$root/tests/component-closure-entrypoints/clokvm.bpf.c" \
	-o "$work/clokvm.bpf.o"
python3 "$root/tests/component-closure-entrypoints/build-continuation-manifest.py" \
	"$work/clokvm.bpf.o" "$work/continuation.bin"
source="$root/tests/component-closure-entrypoints/runner.c"
if [ "$mode" = package ]; then
	source="$root/tests/component-closure-entrypoints/runner-package.c"
fi
cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-I"$root/cmd" -I"$root/kernel/include/uapi" \
	"$source" \
	"$root/cmd/ebpfos-elf.c" "$root/cmd/ebpfos-package.c" \
	"$root/cmd/ebpfos-json.c" "$root/cmd/ebpfos-sha256.c" -o "$work/runner"

mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt/closure"
cp /bin/busybox "$work/root/bin/"
cp "$work/runner" "$work/root/bin/runner"
cp "$work/clokvm.bpf.o" "$work/root/opt/closure/"
cp "$work/continuation.bin" "$work/root/opt/closure/"
printf '#!/bin/busybox sh\n/bin/busybox mount -t devtmpfs devtmpfs /dev\n/bin/runner\nstatus=$?\nsync\n/bin/busybox reboot -f\nexit "$status"\n' >"$work/root/init"
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) \
	| gzip -9 >"$work/initramfs.gz"

console="$work/console.log"
set +e
timeout 90 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-kernel "$kernel_out/arch/x86/boot/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
	>"$console" 2>&1
qemu_status=$?
set -e
cat "$console"

if [ "$mode" = package ]; then
	fail() {
		printf 'COMPONENT_PACKAGE_TRANSACTION_KVM_FAIL %s\n' "$1"
		tail -30 "$console"
		exit 1
	}
	[ "$qemu_status" -eq 0 ] || [ "$qemu_status" -eq 124 ] ||
		fail "qemu_status=$qemu_status"
	grep -q 'PREPARED syscall/entry.one' "$console" ||
		fail "first_member_not_loaded"
	grep -q 'PREPARED syscall/entry.two' "$console" ||
		fail "second_member_not_loaded"
	grep -q 'PUBLISHED members=2 expected_epoch=7 target_epoch=8 publish_calls=1' \
		"$console" || fail "atomic_publish_missing"
	for stage in 0 1 2 3 4; do
		grep -q "ROLLBACK stage=$stage visible_epoch=7 published=0" \
			"$console" || fail "rollback_stage_$stage_missing"
	done
	grep -q 'MANIFEST_ROLLBACK errno=EKEYREJECTED published=0 fds=0' \
		"$console" || fail "manifest_rollback_missing"
	grep -q 'MEMBER_ROLLBACK errno=EKEYREJECTED published=0 fds=0' \
		"$console" || fail "member_rollback_missing"
	grep -q 'IDENTITY_ROLLBACK member=1 errno=EKEYREJECTED metadata_closed=1 partial_closed=1' \
		"$console" || fail "identity_rollback_missing"
	grep -q 'COMPONENT_PACKAGE_TRANSACTION_PASS .*continuation_exact=1 .*metadata_frozen=1' \
		"$console" || fail "pass_token_missing"
	printf 'COMPONENT_PACKAGE_TRANSACTION_KVM_PASS\n'
	exit 0
fi

exit "$qemu_status"
