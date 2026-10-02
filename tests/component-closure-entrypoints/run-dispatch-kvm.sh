#!/bin/sh
# SPDX-License-Identifier: MIT
#
# Real-KVM proof that the production typed dispatcher routes one component
# package's methods through its published roles.
#
# Two entrypoints of ONE object are sealed and published as two component roles.
# Every call goes through bpf_ebpfos_executor_root_call with a typed
# 304-byte frame:
#
#   role 0 / method 0 must reach entry.one  -> 5*3+1 = 16
#   role B / method 47 must reach entry.two  -> 5*5+2 = 27
#   an unknown role has no route (ENOENT); a wrong method enters the selected
#   provider and is rejected by its contract;
#   a replacement moves both calls to the new epoch with the same handles.
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:?kernel output directory required}
result=${2:-}
tests="$root/tests/component-closure-entrypoints"
work=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-dispatch-kvm.XXXXXX")
trap '[ ! -e "$work" ] || find "$work" -depth -delete' EXIT HUP INT TERM

for name in dispatch caller-dispatch; do
	clang -target bpf -O2 -g -D__TARGET_ARCH_x86 -I"$root/components/include" \
		-Wall -Wextra -Werror -c "$tests/$name.bpf.c" \
		-o "$work/$name.bpf.o"
done
bpftool="$root/kernel/tools/bpf/bpftool/bpftool"
btf=$($bpftool btf dump file "$kernel_out/vmlinux" format raw)
call_id=$(printf '%s\n' "$btf" | awk '$2=="FUNC"&&$3=="\047bpf_ebpfos_executor_root_call\047"{gsub(/[][]/,"",$1);print $1}')
test -n "$call_id"

python3 "$root/tests/component-call-execution/package.py" \
	--output "$work/package" --names entry-one entry-two

cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-DDISPATCH_CALL_BTF_ID="$call_id" \
	-I"$root/cmd" -I"$root/kernel/include/uapi" \
	"$tests/runner-dispatch.c" "$root/cmd/ebpfos-elf.c" \
	"$root/cmd/ebpfos-sha256.c" -o "$work/runner"
cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-I"$root/runtime/include" -I"$root/kernel/include/uapi" \
	"$root/cmd/ebpfosctl.c" "$root/runtime/ebpfos_control.c" \
	-o "$work/ebpfosctl"

mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt/dispatch"
cp /bin/busybox "$work/root/bin/"
cp "$work/runner" "$work/root/bin/runner"
cp "$work/ebpfosctl" "$work/root/bin/ebpfosctl"
cp "$work/dispatch.bpf.o" "$work/root/opt/dispatch/"
cp "$work/caller-dispatch.bpf.o" "$work/root/opt/dispatch/caller.bpf.o"
cp "$work/package"/* "$work/root/opt/dispatch/"
printf '#!/bin/busybox sh\n/bin/busybox mount -t devtmpfs devtmpfs /dev\n/bin/runner\nstatus=$?\nsync\n/bin/busybox reboot -f\nexit "$status"\n' >"$work/root/init"
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) \
	| gzip -9 >"$work/initramfs.gz"

# Capture the serial console and decide on explicit protocol tokens.  The guest
# reboots itself, so QEMU's exit status is 0 whether the runner passed or failed;
# requiring the success token and every negative token is what makes this an
# authentic gate rather than a launch check.
console=$work/console.log
timeout 90 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-kernel "$kernel_out/arch/x86/boot/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
	>"$console" 2>&1
status=$?
if [ -n "$result" ]; then
	mkdir -p "$result"
	cp "$console" "$result/console.log"
fi
sed -n '/IDENT\|LOADED\|ROUTE\|REJECT\|REPLACE\|publish\|seal \|caller\|DISPATCH_PASS\|DISPATCH_FAIL\|Key was rejected\|rolled\|rollback/p' \
	"$console"
fail() {
	printf 'COMPONENT_PACKAGE_DISPATCH_KVM_FAIL %s\n' "$1"
	tail -25 "$console"
	exit 1
}
[ "$status" -eq 0 ] || [ "$status" -eq 124 ] || fail "qemu_status=$status"
grep -q COMPONENT_PACKAGE_DISPATCH_PASS "$console" || fail "no_pass_token"
grep -q 'REJECT wrong_method=EPROTO provider_entered=1' "$console" || fail "no_negative_token"
grep -q 'REPLACE_REFUSED epoch=1' "$console" || fail "no_rollback_token"
grep -q COMPONENT_PACKAGE_DISPATCH_FAIL "$console" && fail "guest_reported_fail"
printf 'COMPONENT_PACKAGE_DISPATCH_KVM_PASS\n'
