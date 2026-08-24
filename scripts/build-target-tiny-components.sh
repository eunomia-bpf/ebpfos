#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
KERNEL=${1:?kernel source directory is required}
KERNEL_OUT=${2:?target kernel output directory is required}
OUTPUT=${3:?component output directory is required}
shift 3
test "$#" -gt 0

case "$KERNEL" in /*) ;; *) KERNEL="$ROOT/$KERNEL" ;; esac
case "$KERNEL_OUT" in /*) ;; *) KERNEL_OUT="$ROOT/$KERNEL_OUT" ;; esac
case "$OUTPUT" in
	"$ROOT"/.build/*) ;;
	*) echo "target component output must stay under $ROOT/.build" >&2; exit 2 ;;
esac

CLANG=${CLANG:-/usr/bin/clang}
LLVM_LINK=${LLVM_LINK:-/usr/bin/llvm-link}
BPFTOOL=${BPFTOOL:-"$ROOT/kernel/tools/bpf/bpftool/bpftool"}
INVENTORY_TOOL="$ROOT/tools/component-gen/target_source_inventory.py"
COMPILER="$ROOT/tools/component-gen/source_component.py"
EFFECTS="$ROOT/tools/component-gen/source-effect-registry.json"
DONOR="$ROOT/tools/component-gen/koperation-donor.json"
CODEGEN_PROFILE=${SOURCE_COMPONENT_CODEGEN_PROFILE:-portable-v1}
STAGE=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-target-components.XXXXXX")
trap 'rm -rf -- "$STAGE"' EXIT HUP INT TERM

test -s "$KERNEL_OUT/vmlinux"
test -x "$CLANG"
test -x "$LLVM_LINK"
test -x "$BPFTOOL"

python3 "$INVENTORY_TOOL" --kernel "$KERNEL" --kernel-out "$KERNEL_OUT" \
	--output "$STAGE/inventory" --spec "$@"

components=0
for spec in "$@"; do
	component=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["component_id"])' "$spec")
	case "$component" in
		*[!A-Za-z0-9._-]*|'') echo "invalid component id: $component" >&2; exit 2 ;;
	esac
	package="$STAGE/packages/$component"
	mkdir -p "$(dirname -- "$package")"
	python3 "$COMPILER" generate --root "$ROOT" --kernel "$KERNEL" \
		--kernel-out "$KERNEL_OUT" --spec "$spec" \
		--inventory "$STAGE/inventory/entities.ndjson" \
		--effect-registry "$EFFECTS" --donor-manifest "$DONOR" \
		--output "$package" --clang "$CLANG" --llvm-link "$LLVM_LINK" \
		--bpftool "$BPFTOOL" --codegen-profile "$CODEGEN_PROFILE"
	python3 "$COMPILER" verify --root "$ROOT" --kernel "$KERNEL" \
		--kernel-out "$KERNEL_OUT" --spec "$spec" \
		--inventory "$STAGE/inventory/entities.ndjson" \
		--effect-registry "$EFFECTS" --donor-manifest "$DONOR" \
		--output "$package" --clang "$CLANG" --llvm-link "$LLVM_LINK" \
		--bpftool "$BPFTOOL" --codegen-profile "$CODEGEN_PROFILE"
	components=$((components + 1))
done

test ! -L "$OUTPUT"
if [ -e "$OUTPUT" ]; then
	find "$OUTPUT" -depth -mindepth 1 -delete
	rmdir "$OUTPUT"
fi
mkdir -p "$(dirname -- "$OUTPUT")"
mv "$STAGE" "$OUTPUT"
trap - EXIT HUP INT TERM
printf '%s\n' "EBPFOS_TARGET_SOURCE_COMPONENTS_PASS components=$components codegen_profile=$CODEGEN_PROFILE unknown=0 native_fallback=0 whole_target_claim=NOT_MADE output=$OUTPUT"
