#!/bin/sh
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${KERNEL_OUT:?KERNEL_OUT is required}
output=${WHOLE_IMAGE_OUT:?WHOLE_IMAGE_OUT is required}
objtool=${WHOLE_IMAGE_OBJTOOL:?WHOLE_IMAGE_OBJTOOL is required}
objdump=${WHOLE_IMAGE_OBJDUMP:?WHOLE_IMAGE_OBJDUMP is required}
initramfs=${WHOLE_IMAGE_INITRAMFS:?WHOLE_IMAGE_INITRAMFS is required}
source_component=${WHOLE_IMAGE_SOURCE_COMPONENT:-}
tool="$root/tools/component-gen/whole_image.py"
mutator="$root/tests/whole-image/mutate.py"
temporary=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-whole-image.XXXXXX")
trap 'rm -rf -- "$temporary"' EXIT HUP INT TERM

test -s "$kernel_out/vmlinux"
test -x "$objtool"
test -x "$objdump"
test -s "$initramfs"

verify()
{
    set -- python3 "$tool" verify \
        --manifest-dir "$1" \
        --vmlinux "$kernel_out/vmlinux" \
        --modules-dir "$kernel_out" \
        --initramfs "$initramfs"
    if test -n "$source_component"; then
        set -- "$@" --source-component "$source_component"
    fi
    "$@"
}

if test ! -d "$output"; then
    set -- python3 "$tool" inventory \
        --vmlinux "$kernel_out/vmlinux" \
        --modules-dir "$kernel_out" \
        --initramfs "$initramfs" \
        --objdump "$objdump" \
        --objtool "$objtool" \
        --output "$output"
    if test -n "$source_component"; then
        set -- "$@" --source-component "$source_component"
    fi
    "$@"
fi

verify "$output"

for mutant in delete-classification delete-root wrong-symbol-entity \
    wrong-state-region wrong-wax-executable-view wrong-relocation-owner \
    ordinary-x86-koperation lost-classification-provenance \
    forged-source-binding; do
    cp -a --reflink=auto "$output" "$temporary/$mutant"
    python3 "$mutator" "$mutant" "$temporary/$mutant"
    if verify "$temporary/$mutant"; then
        echo "$mutant mutant unexpectedly passed" >&2
        exit 1
    fi
done

source_binding_result=not-provided
if test -n "$source_component"; then
    if python3 "$tool" verify \
        --manifest-dir "$output" \
        --vmlinux "$kernel_out/vmlinux" \
        --modules-dir "$kernel_out" \
        --initramfs "$initramfs"; then
        echo 'missing-source-binding mutant unexpectedly passed' >&2
        exit 1
    fi
    source_binding_result=missing-source-binding
fi

printf '%s source_binding=%s\n' \
    'WHOLE_IMAGE_MUTANTS_PASS delete-classification delete-root wrong-symbol-entity wrong-state-region wrong-wax-executable-view wrong-relocation-owner ordinary-x86-koperation lost-classification-provenance forged-source-binding' \
    "$source_binding_result"
