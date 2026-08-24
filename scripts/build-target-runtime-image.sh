#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
PACKAGE_A=${1:?source component package A required}
PACKAGE_B=${2:?source component package B required}
KERNEL_OUT=${3:?target kernel output required}
OUTPUT=${4:?runtime image output required}
RUNNER=${5:?runtime runner output required}
NUCLEUS_DIR="$KERNEL_OUT/kernel/ebpfos"
LINEAGE="$KERNEL_OUT/ebpfos-target-config-lineage.json"
HEADER_STAGE=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-runtime-uapi.XXXXXX")
trap 'rm -rf -- "$HEADER_STAGE"' EXIT HUP INT TERM

case "$OUTPUT" in "$ROOT/.build/"*) ;; *)
	echo "output must be under .build" >&2
	exit 2
	;;
esac
for object in koperation-generated.o koperation.o runtime_root.o; do
	test -s "$NUCLEUS_DIR/$object"
done
test -s "$LINEAGE"
test ! -L "$OUTPUT"
if [ -e "$OUTPUT" ]; then
	find "$OUTPUT" -depth -mindepth 1 -delete
	rmdir "$OUTPUT"
fi
mkdir -p "$(dirname -- "$OUTPUT")" "$(dirname -- "$RUNNER")"
PYTHONPATH="$ROOT/tools/component-gen" python3 \
	"$ROOT/tools/component-gen/target_runtime_image.py" \
	--package-a "$PACKAGE_A" --package-b "$PACKAGE_B" \
	--nucleus-object "$NUCLEUS_DIR/koperation-generated.o" \
	--nucleus-object "$NUCLEUS_DIR/koperation.o" \
	--nucleus-object "$NUCLEUS_DIR/runtime_root.o" \
	--config-lineage "$LINEAGE" --output "$OUTPUT"
mkdir -p "$HEADER_STAGE/linux"
cp "$ROOT/kernel/include/uapi/linux/ebpfos_runtime.h" "$HEADER_STAGE/linux/"
cc -O2 -static -Wall -Wextra -Werror \
	-I"$ROOT/cmd" -I"$HEADER_STAGE" \
	-I"$PACKAGE_A" -I"$OUTPUT" \
	"$ROOT/cmd/ebpfos-target-root-test.c" \
	"$ROOT/cmd/ebpfos-elf.c" "$ROOT/cmd/ebpfos-sha256.c" \
	-o "$RUNNER" -pthread
printf '%s\n' \
	"EBPFOS_TARGET_RUNTIME_RUNNER_PASS sha256=$(sha256sum "$RUNNER" | awk '{print $1}')"
