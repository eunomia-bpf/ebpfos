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
