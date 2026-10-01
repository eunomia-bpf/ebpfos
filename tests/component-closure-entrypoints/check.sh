#!/bin/sh
# SPDX-License-Identifier: MIT
#
# Host-side build and closure check for one component with many entrypoints.
# Needs no kernel: the KVM half is run-kvm.sh.
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
out="$root/.build/tests/component-closure-entrypoints"
tmp=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-closure.XXXXXX")
trap 'rm -rf -- "$tmp"' EXIT HUP INT TERM

mkdir -p "$out"
clang -target bpf -D__TARGET_ARCH_x86 -O2 -g -Wall -Wextra -Werror \
	-c "$root/tests/component-closure-entrypoints/clokvm.bpf.c" \
	-o "$out/clokvm.bpf.o"
clang -target bpf -D__TARGET_ARCH_x86 -O2 -g -Wall -Wextra -Werror \
	-c "$root/tests/component-closure-entrypoints/caller-dispatch.bpf.c" \
	-o "$out/caller-dispatch.bpf.o"

# The object must carry one shared closure and two entrypoints, so the test
# cannot pass by the compiler inlining every helper into its caller.
text=$(readelf -SW "$out/clokvm.bpf.o" | awk '$3=="PROGBITS" && $2==".text" {print $7}')
entries=$(readelf -sW "$out/clokvm.bpf.o" | awk '$4=="FUNC" && $7!="UND" {print $8}' \
	| grep -c '^entry_' || true)
helpers=$(readelf -sW "$out/clokvm.bpf.o" | awk '$4=="FUNC" && $7!="UND" {print $8}' \
	| grep -c -E '^(base|nested)$' || true)
test -n "$text" && test "$text" != 0
test "$entries" = 2
test "$helpers" = 2

cc -O1 -std=c11 -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ -I"$root/cmd" \
	"$root/tests/component-closure-entrypoints/test-closure.c" \
	"$root/cmd/ebpfos-sha256.c" -o "$tmp/test-closure"
"$tmp/test-closure" "$out/clokvm.bpf.o" "$out/caller-dispatch.bpf.o"

# The direct two-role guest runner must still link against the current UAPI.
cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-DDISPATCH_CALL_BTF_ID=1 \
	-I"$root/cmd" -I"$root/kernel/include/uapi" \
	"$root/tests/component-closure-entrypoints/runner-dispatch.c" \
	"$root/cmd/ebpfos-elf.c" "$root/cmd/ebpfos-sha256.c" \
	-o "$tmp/runner-dispatch"
printf '%s\n' 'COMPONENT_CLOSURE_ENTRYPOINTS_CHECK_PASS entries=2 helpers=2 object=ONE'
