#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
tmp=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-call-execution.XXXXXX")
trap 'rm -rf -- "$tmp"' EXIT HUP INT TERM

cc -O2 -Wall -Wextra -Werror -I"$root/cmd" \
	"$root/tests/component-call-execution/test-load-identity.c" \
	"$root/cmd/ebpfos-elf.c" "$root/cmd/ebpfos-sha256.c" \
	-o "$tmp/test-load-identity"
"$tmp/test-load-identity"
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
