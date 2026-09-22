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
"$tmp/test-closure" "$out/clokvm.bpf.o"

cc -O1 -std=c11 -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ -I"$root/cmd" \
	"$root/tests/component-closure-entrypoints/test-package.c" \
	"$root/cmd/ebpfos-package.c" "$root/cmd/ebpfos-json.c" \
	-o "$tmp/test-package"
"$tmp/test-package"

cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-I"$root/cmd" -I"$root/kernel/include/uapi" \
	"$root/tests/component-closure-entrypoints/runner.c" \
	"$root/cmd/ebpfos-elf.c" "$root/cmd/ebpfos-package.c" \
	"$root/cmd/ebpfos-json.c" "$root/cmd/ebpfos-sha256.c" -o "$tmp/runner"

printf '%s\n' 'COMPONENT_CLOSURE_ENTRYPOINTS_CHECK_PASS entries=2 helpers=2 object=ONE'

# The package transaction runner is built here too, so a link or prototype
# break in the manifest API fails without needing a kernel.
cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-I"$root/cmd" -I"$root/kernel/include/uapi" \
	"$root/tests/component-closure-entrypoints/runner-package.c" \
	"$root/cmd/ebpfos-elf.c" "$root/cmd/ebpfos-package.c" \
	"$root/cmd/ebpfos-json.c" "$root/cmd/ebpfos-sha256.c" \
	-o "$tmp/runner-package"

# The package-to-dispatcher ABI bridge is host-checkable: the serializers must
# satisfy every condition the kernel's validators enforce, byte for byte.
cc -O1 -std=c11 -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ -I"$root/cmd" \
	"$root/tests/component-closure-entrypoints/test-dispatch-abi.c" \
	"$root/cmd/ebpfos-package.c" "$root/cmd/ebpfos-json.c" \
	-o "$tmp/test-dispatch-abi"
"$tmp/test-dispatch-abi"

python3 "$root/tests/component-closure-entrypoints/build-continuation-manifest.py" \
	"$out/clokvm.bpf.o" "$tmp/continuation.bin"
test "$(wc -c <"$tmp/continuation.bin")" = 12336

# And the production dispatch runner must build, so a manifest/dispatcher
# prototype break fails without needing a kernel.
cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-DDISPATCH_CALL_BTF_ID=1 -DDISPATCH_PUBLISH_BTF_ID=2 \
	-I"$root/cmd" -I"$root/kernel/include/uapi" \
	"$root/tests/component-closure-entrypoints/runner-dispatch.c" \
	"$root/cmd/ebpfos-elf.c" "$root/cmd/ebpfos-package.c" \
	"$root/cmd/ebpfos-json.c" "$root/cmd/ebpfos-sha256.c" \
	-o "$tmp/runner-dispatch"
