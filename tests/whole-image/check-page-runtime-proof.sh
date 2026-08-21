#!/bin/sh
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
inventory=${WHOLE_IMAGE_OUT:?WHOLE_IMAGE_OUT is required}
batch=${WHOLE_IMAGE_PAGE_OUT:?WHOLE_IMAGE_PAGE_OUT is required}
semantics=${WHOLE_IMAGE_PAGE_SEMANTICS:?WHOLE_IMAGE_PAGE_SEMANTICS is required}
vmlinux=${WHOLE_IMAGE_VMLINUX:?WHOLE_IMAGE_VMLINUX is required}
objdump=${WHOLE_IMAGE_OBJDUMP:?WHOLE_IMAGE_OBJDUMP is required}
result=${WHOLE_IMAGE_PAGE_RESULT:?WHOLE_IMAGE_PAGE_RESULT is required}
bzimage=${WHOLE_IMAGE_PAGE_BZIMAGE:?WHOLE_IMAGE_PAGE_BZIMAGE is required}
initramfs=${WHOLE_IMAGE_PAGE_INITRAMFS:?WHOLE_IMAGE_PAGE_INITRAMFS is required}
parent=${WHOLE_IMAGE_PAGE_EXPECTED_PARENT:?WHOLE_IMAGE_PAGE_EXPECTED_PARENT is required}
kernel=${WHOLE_IMAGE_PAGE_EXPECTED_KERNEL:?WHOLE_IMAGE_PAGE_EXPECTED_KERNEL is required}
checked=${WHOLE_IMAGE_PAGE_CERTIFICATE:-}
tool="$root/tools/component-gen/whole_image_page_proof.py"
temporary=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-page-runtime-proof.XXXXXX")
trap 'rm -rf -- "$temporary"' EXIT HUP INT TERM

PYTHONDONTWRITEBYTECODE=1 python3 -m py_compile \
	"$root/tools/component-gen/whole_image_pages.py" "$tool"
set -- --batch "$batch" --inventory "$inventory" --vmlinux "$vmlinux" \
	--objdump "$objdump" --semantics "$semantics" --result "$result" \
	--bzimage "$bzimage" --initramfs "$initramfs" --expected-parent "$parent" \
	--expected-kernel "$kernel"
python3 "$tool" generate "$@" --output "$temporary/certificate"
python3 "$tool" verify "$@" --output "$temporary/certificate"
if test -n "$checked"; then
	diff -ru -- "$temporary/certificate" "$checked"
	python3 "$tool" verify "$@" --output "$checked"
fi
