#!/bin/sh
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
inventory=${WHOLE_IMAGE_OUT:?WHOLE_IMAGE_OUT is required}
generator=${KOPERATION_GENERATOR_CERTIFICATE:?KOPERATION_GENERATOR_CERTIFICATE is required}
run=${KOPERATION_RUN:?KOPERATION_RUN is required}
vmlinux=${KOPERATION_VMLINUX:?KOPERATION_VMLINUX is required}
modules=${KOPERATION_MODULES_DIR:-}
bzimage=${KOPERATION_BZIMAGE:?KOPERATION_BZIMAGE is required}
initramfs=${KOPERATION_INITRAMFS:?KOPERATION_INITRAMFS is required}
parent=${KOPERATION_EXPECTED_PARENT:?KOPERATION_EXPECTED_PARENT is required}
kernel=${KOPERATION_EXPECTED_KERNEL:?KOPERATION_EXPECTED_KERNEL is required}
run_id=${KOPERATION_EXPECTED_RUN_ID:?KOPERATION_EXPECTED_RUN_ID is required}
checked=${KOPERATION_PROOF_CERTIFICATE:-}
stale_inventory=${KOPERATION_STALE_MANIFEST_DIR:?KOPERATION_STALE_MANIFEST_DIR is required}
tool="$root/tools/component-gen/whole_image_proof.py"
temporary=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-whole-image-proof.XXXXXX")
trap 'rm -rf -- "$temporary"' EXIT HUP INT TERM

"$root/kernel/scripts/extract-vmlinux" "$bzimage" > "$temporary/extracted-vmlinux"

set -- \
    --manifest-dir "$inventory" \
    --generator-certificate "$generator" \
    --run-dir "$run" \
    --vmlinux "$vmlinux" \
    --bzimage "$bzimage" \
    --extracted-vmlinux "$temporary/extracted-vmlinux" \
    --initramfs "$initramfs" \
    --operation page-table.read-cr3-root \
    --expected-parent "$parent" \
    --expected-kernel "$kernel" \
    --expected-run-id "$run_id"
if test -n "$modules"; then
    set -- "$@" --modules-dir "$modules"
fi

python3 "$tool" bind "$@" --output "$temporary/certificate.json"
python3 "$tool" verify "$@" --certificate "$temporary/certificate.json"
if test -n "$checked"; then
    cmp "$temporary/certificate.json" "$checked"
    python3 "$tool" verify "$@" --certificate "$checked"
fi

python3 - "$temporary/certificate.json" "$temporary" <<'PY'
import json
import pathlib
import sys

source = pathlib.Path(sys.argv[1])
output = pathlib.Path(sys.argv[2])
base = json.loads(source.read_text(encoding="ascii"))
mutants = {
    "missing": lambda value: value.update(operation_proofs=[]),
    "forged-proof-hash": lambda value: value["operation_proofs"][0]["evidence"].update(proof_program_sha256="f" * 64),
    "wrong-entity-id": lambda value: value["operation_proofs"][0]["entity"].update(entity_id="sha256:" + "0" * 64),
    "wrong-entity-sha": lambda value: value["operation_proofs"][0]["entity"].update(entity_sha256="sha256:" + "0" * 64),
}
for name, mutate in mutants.items():
    value = json.loads(json.dumps(base))
    mutate(value)
    (output / f"{name}.json").write_text(
        json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="ascii",
    )
PY

for mutant in missing forged-proof-hash wrong-entity-id wrong-entity-sha; do
    if python3 "$tool" verify "$@" --certificate "$temporary/$mutant.json"; then
        echo "$mutant mutant unexpectedly passed" >&2
        exit 1
    fi
done

if python3 "$tool" verify "$@" --manifest-dir "$stale_inventory" \
        --certificate "$temporary/certificate.json"; then
    echo "wrong inventory provenance mutant unexpectedly passed" >&2
    exit 1
fi

if python3 "$tool" verify "$@" --expected-kernel "0000000000000000000000000000000000000000" \
        --certificate "$temporary/certificate.json"; then
    echo "wrong kernel provenance mutant unexpectedly passed" >&2
    exit 1
fi

printf '%s\n' \
    'WHOLE_IMAGE_KOPERATION_PROOF_MUTANTS_PASS missing forged-proof-hash wrong-entity-id wrong-entity-sha wrong-inventory wrong-kernel'
