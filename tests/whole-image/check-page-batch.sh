#!/bin/sh
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
inventory=${WHOLE_IMAGE_OUT:?WHOLE_IMAGE_OUT is required}
output=${WHOLE_IMAGE_PAGE_OUT:?WHOLE_IMAGE_PAGE_OUT is required}
semantics=${WHOLE_IMAGE_PAGE_SEMANTICS:?WHOLE_IMAGE_PAGE_SEMANTICS is required}
vmlinux=${WHOLE_IMAGE_VMLINUX:?WHOLE_IMAGE_VMLINUX is required}
objdump=${WHOLE_IMAGE_OBJDUMP:?WHOLE_IMAGE_OBJDUMP is required}
tool="$root/tools/component-gen/whole_image_pages.py"
mutator="$root/tests/whole-image/page-proof-mutants.py"
mov_immediate_test="$root/tests/whole-image/mov-immediate-test.py"
lea_test="$root/tests/whole-image/lea-test.py"
mov_memory_test="$root/tests/whole-image/mov-memory-test.py"
temporary=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-page-batch.XXXXXX")
trap 'rm -rf -- "$temporary"' EXIT HUP INT TERM

test -s "$inventory/whole-image.manifest.json"
test -s "$vmlinux"
test -s "$semantics"
test -x "$objdump"
PYTHONDONTWRITEBYTECODE=1 python3 -m py_compile \
	"$tool" "$mutator" "$mov_immediate_test" "$lea_test" "$mov_memory_test"
python3 "$mov_immediate_test" --semantics "$semantics" --tool "$tool"
python3 "$lea_test" --semantics "$semantics" --tool "$tool"
python3 "$mov_memory_test" --semantics "$semantics" --tool "$tool"

if test ! -d "$output"; then
	python3 "$tool" generate \
		--manifest-dir "$inventory" --vmlinux "$vmlinux" \
		--semantics "$semantics" --objdump "$objdump" --output "$output"
fi
python3 "$tool" verify \
	--manifest-dir "$inventory" --vmlinux "$vmlinux" \
	--semantics "$semantics" --objdump "$objdump" --output "$output"
python3 "$mutator" --batch "$output" --semantics "$semantics" \
	--tool "$tool" --vmlinux "$vmlinux"

${CC:-cc} -std=gnu11 -O2 -Wall -Wextra -Werror \
	-I"$root/cmd" -I"$output" "$root/cmd/ebpfos-bulk-proof-test.c" \
	"$root/cmd/ebpfos-sha256.c" -o "$temporary/ebpfos-bulk-proof-test"
printf '%s\n' 'WHOLE_IMAGE_PAGE_BATCH_FOCUSED_PASS page_claim=NOT_MADE'
