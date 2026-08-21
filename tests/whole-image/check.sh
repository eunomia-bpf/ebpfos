#!/bin/sh
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${KERNEL_OUT:?KERNEL_OUT is required}
bpf_out=${BPF_OUT:?BPF_OUT is required}
output=${WHOLE_IMAGE_OUT:?WHOLE_IMAGE_OUT is required}
objtool=${WHOLE_IMAGE_OBJTOOL:?WHOLE_IMAGE_OBJTOOL is required}
tool="$root/tools/component-gen/whole_image.py"
mutator="$root/tests/whole-image/mutate.py"
temporary=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-whole-image.XXXXXX")
trap 'rm -rf -- "$temporary"' EXIT HUP INT TERM

test -s "$kernel_out/vmlinux"
test -x "$objtool"
test -d "$bpf_out"
test "$(find "$bpf_out" -type f -name '*.bpf.o' | wc -l)" -gt 0

if test ! -d "$output"; then
    python3 "$tool" inventory \
        --vmlinux "$kernel_out/vmlinux" \
        --modules-dir "$kernel_out" \
        --bpf-dir "$bpf_out" \
        --objtool "$objtool" \
        --output "$output"
fi

python3 "$tool" verify \
    --manifest-dir "$output" \
    --vmlinux "$kernel_out/vmlinux" \
    --modules-dir "$kernel_out" \
    --bpf-dir "$bpf_out"

cp -a --reflink=auto "$output" "$temporary/delete-classification"
python3 "$mutator" delete-classification "$temporary/delete-classification"
if python3 "$tool" verify --manifest-dir "$temporary/delete-classification"; then
    echo "delete-classification mutant unexpectedly passed" >&2
    exit 1
fi

cp -a --reflink=auto "$output" "$temporary/delete-root"
python3 "$mutator" delete-root "$temporary/delete-root"
if python3 "$tool" verify --manifest-dir "$temporary/delete-root"; then
    echo "delete-root mutant unexpectedly passed" >&2
    exit 1
fi

cp -a --reflink=auto "$output" "$temporary/wrong-symbol-entity"
python3 "$mutator" wrong-symbol-entity "$temporary/wrong-symbol-entity"
if python3 "$tool" verify --manifest-dir "$temporary/wrong-symbol-entity"; then
    echo "wrong-symbol-entity mutant unexpectedly passed" >&2
    exit 1
fi

printf '%s\n' \
    'WHOLE_IMAGE_MUTANTS_PASS delete-classification delete-root wrong-symbol-entity'
