#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
OUT=${2:-"$ROOT/.build/bpf-native"}
CLANG=${CLANG:-clang}
MVP_ROOT_PACKAGE="$OUT/mvp-root-package"

command -v "$CLANG" >/dev/null || {
	echo "missing $CLANG" >&2
	exit 2
}
printf 'int x;' | "$CLANG" -target bpf -x c -c -o /dev/null - 2>/dev/null || {
	echo "$CLANG does not include the BPF backend" >&2
	exit 2
}

mkdir -p "$OUT"
for variant in 1 2; do
	"$CLANG" -target bpf -O2 -g -D__TARGET_ARCH_x86 \
		-DEBPFOS_COMPONENT_CALL_TEST_VARIANT="$variant" \
		-I"$ROOT/components/include" -Wall -Wextra -Werror \
		-c "$ROOT/components/mvp/root/component_call_test_provider.bpf.c" \
		-o "$OUT/component_call_test_provider_v$variant.bpf.o"
done

"$CLANG" -target bpf -O2 -g -D__TARGET_ARCH_x86 \
	-I"$ROOT/components/include" -Wall -Wextra -Werror \
	-c "$ROOT/components/mvp/root/mmu_root_state.bpf.c" \
	-o "$OUT/mmu_root_state.bpf.o"

python3 "$ROOT/tools/component-gen/typed_root_gen.py" generate \
	--matrix "$ROOT/contracts/platform/x86_64-kvm-virtio.mvp.json" \
	--output "$MVP_ROOT_PACKAGE"
python3 "$ROOT/tools/component-gen/typed_root_gen.py" verify \
	--matrix "$ROOT/contracts/platform/x86_64-kvm-virtio.mvp.json" \
	--output "$MVP_ROOT_PACKAGE"

"$CLANG" -target bpf -O2 -g -D__TARGET_ARCH_x86 \
	-I"$ROOT/components/include" -I"$MVP_ROOT_PACKAGE" \
	-Wall -Wextra -Werror \
	-c "$ROOT/components/mvp/root/root_transaction.bpf.c" \
	-o "$OUT/mvp-root-transaction.bpf.o"

printf '%s\n' \
	"EBPFOS_GENERIC_COMPONENT_BUILD_PASS components=4 manual_file_objects=0"
