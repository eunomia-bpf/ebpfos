#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
INPUT=${1:?immutable ramfs input required}
BUSYBOX=${2:?static BusyBox required}
OUTPUT=${3:?immutable ramfs output required}
STAGE=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-immutable-ramfs.XXXXXX")
trap 'rm -rf -- "$STAGE"' EXIT HUP INT TERM

test -f "$INPUT"
test -x "$BUSYBOX"
test ! -e "$OUTPUT"
cp -- "$INPUT" "$STAGE/ramfs-input.json"
for source in hello inittab rcS; do
	cp -- "$(dirname -- "$INPUT")/$source" "$STAGE/$source"
done
cp -- "$BUSYBOX" "$STAGE/busybox"
python3 "$ROOT/tools/component-gen/target_immutable_ramfs.py" \
	--input "$STAGE/ramfs-input.json" --output "$OUTPUT"
