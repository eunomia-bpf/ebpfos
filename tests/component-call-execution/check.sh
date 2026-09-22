#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
tmp=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-call-execution.XXXXXX")
trap 'rm -rf -- "$tmp"' EXIT HUP INT TERM

for fragment in \
	"$root/configs/ebpfos-upstream-jit-compiler-kvm-x86_64.config" \
	"$root/configs/ebpfos-target-tiny-kvm-diagnostic-x86_64.config"; do
	grep -qx 'CONFIG_X86_IOPL_IOPERM=y' "$fragment"
	grep -qx 'CONFIG_DEVPORT=y' "$fragment"
done
for builder in \
	"$root/scripts/build-selfhost-successor-compiler-kernel.sh" \
	"$root/scripts/build-target-tiny.sh"; do
	grep -q 'CONFIG_X86_IOPL_IOPERM=y' "$builder"
	grep -q 'CONFIG_DEVPORT=y' "$builder"
done
# The three KVM gates must each refuse a kernel that cannot provide the exit
# channel, and must each require the raw guest token *and* the decoded guest
# status rather than accepting QEMU's own zero.  Those are script invariants:
# they hold without a boot, and they are what stopped the old
# reboot-and-exit-zero path from standing in for a workload result.
for gate in \
	"$root/scripts/run-selfhost-successor-stage-qemu.sh" \
	"$root/scripts/run-upstream-jit-compiler-kvm.sh" \
	"$root/tests/component-call-execution/run-kvm.sh"; do
	grep -q 'CONFIG_X86_IOPL_IOPERM=y' "$gate"
	grep -q 'isa-debug-exit' "$gate"
	grep -qE 'status & 1|code & 1|qemu_status & 1' "$gate"
done
grep -q 'EBPFOS_SELFHOST_SUCCESSOR_WORKLOAD_KVM_PASS' \
	"$root/scripts/run-selfhost-successor-stage-qemu.sh"
grep -q 'EBPFOS_UPSTREAM_JIT_COMPILER_KVM_GUEST_PASS' \
	"$root/scripts/run-upstream-jit-compiler-kvm.sh"
grep -q 'workload_token' "$root/tests/component-call-execution/run-kvm.sh"

cc -O2 -Wall -Wextra -Werror -I"$root/cmd" \
	"$root/tests/component-call-execution/test-load-identity.c" \
	"$root/cmd/ebpfos-elf.c" "$root/cmd/ebpfos-sha256.c" \
	-o "$tmp/test-load-identity"
"$tmp/test-load-identity"
cc -O2 -static -Wall -Wextra -Werror \
	"$root/tests/component-call-execution/guest-debug-exit.c" \
	-o "$tmp/guest-debug-exit"
cc -O2 -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-DCOMPONENT_CALL_BTF_ID=1 -DCOMPONENT_PUBLISH_BTF_ID=2 \
	-I"$root/cmd" -I"$root/kernel/include/uapi" \
	"$root/tests/component-call-execution/runner.c" \
	"$root/cmd/ebpfos-elf.c" "$root/cmd/ebpfos-sha256.c" \
	-o "$tmp/runner"
PYTHONPYCACHEPREFIX="$tmp/pycache" python3 -m py_compile \
	"$root/tests/component-call-execution/package.py"
for name in provider provider-noop caller publisher; do
	clang -target bpf -O2 -g -D__TARGET_ARCH_x86 -Wall -Wextra -Werror \
		-c "$root/tests/component-call-execution/$name.bpf.c" -o "$tmp/$name.bpf.o"
done
clang -target bpf -O2 -g -D__TARGET_ARCH_x86 \
	-DCOMPONENT_ROLE=0x43414c4c524f4c44ULL -Wall -Wextra -Werror \
	-c "$root/tests/component-call-execution/caller.bpf.c" \
	-o "$tmp/caller-invalid.bpf.o"
printf '%s\n' 'COMPONENT_CALL_OBJECTS_PASS provider=SEPARATE caller=SEPARATE invalid=SEPARATE publisher=SEPARATE'
