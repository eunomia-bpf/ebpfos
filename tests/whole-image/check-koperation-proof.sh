#!/bin/sh
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
inventory=${WHOLE_IMAGE_OUT:?WHOLE_IMAGE_OUT is required}
generator=${KOPERATION_GENERATOR_CERTIFICATE:?KOPERATION_GENERATOR_CERTIFICATE is required}
contract=${KOPERATION_EVIDENCE_CONTRACT:?KOPERATION_EVIDENCE_CONTRACT is required}
results=${KOPERATION_RESULTS_DIR:-"$root/results"}
vmlinux=${KOPERATION_VMLINUX:?KOPERATION_VMLINUX is required}
modules=${KOPERATION_MODULES_DIR:-}
bzimage=${KOPERATION_BZIMAGE:?KOPERATION_BZIMAGE is required}
initramfs=${KOPERATION_INITRAMFS:?KOPERATION_INITRAMFS is required}
parent=${KOPERATION_EXPECTED_PARENT:?KOPERATION_EXPECTED_PARENT is required}
kernel=${KOPERATION_EXPECTED_KERNEL:?KOPERATION_EXPECTED_KERNEL is required}
checked=${KOPERATION_PROOF_CERTIFICATE:-}
stale_inventory=${KOPERATION_STALE_MANIFEST_DIR:?KOPERATION_STALE_MANIFEST_DIR is required}
legacy_certificate=${KOPERATION_LEGACY_CERTIFICATE:?KOPERATION_LEGACY_CERTIFICATE is required}
legacy_manifest=${KOPERATION_LEGACY_MANIFEST_DIR:?KOPERATION_LEGACY_MANIFEST_DIR is required}
tool="$root/tools/component-gen/whole_image_proof.py"
mutator="$root/tests/whole-image/koperation-proof-test.py"
temporary=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-whole-image-proof.XXXXXX")
trap 'rm -rf -- "$temporary"' EXIT HUP INT TERM

"$root/kernel/scripts/extract-vmlinux" "$bzimage" > "$temporary/extracted-vmlinux"

set -- \
    --manifest-dir "$inventory" \
    --generator-certificate "$generator" \
    --evidence-contract "$contract" \
    --results-dir "$results" \
    --vmlinux "$vmlinux" \
    --bzimage "$bzimage" \
    --extracted-vmlinux "$temporary/extracted-vmlinux" \
    --initramfs "$initramfs" \
    --expected-parent "$parent" \
    --expected-kernel "$kernel"
if test -n "$modules"; then
    set -- "$@" --modules-dir "$modules"
fi

python3 "$tool" bind "$@" --output "$temporary/certificate.json"
python3 "$tool" verify "$@" --certificate "$temporary/certificate.json"
if test -n "$checked"; then
    cmp "$temporary/certificate.json" "$checked"
    python3 "$tool" verify "$@" --certificate "$checked"
fi

python3 "$mutator" mutate \
    --certificate "$temporary/certificate.json" \
    --generator "$generator" \
    --contract "$contract" \
    --output "$temporary"

for mutant in "$temporary"/generator-*.json; do
    if python3 "$tool" bind "$@" --generator-certificate "$mutant" \
            --output "$temporary/should-not-exist-generator.json"; then
        echo "generator mutant unexpectedly passed: $mutant" >&2
        exit 1
    fi
done
for mutant in "$temporary"/contract-*.json; do
    if python3 "$tool" bind "$@" --evidence-contract "$mutant" \
            --output "$temporary/should-not-exist-contract.json"; then
        echo "evidence-contract mutant unexpectedly passed: $mutant" >&2
        exit 1
    fi
done

cp -a --reflink=auto "$inventory" "$temporary/duplicate-target"
python3 "$mutator" duplicate-target \
    --certificate "$temporary/certificate.json" \
    --manifest "$temporary/duplicate-target"
if python3 "$tool" bind "$@" --manifest-dir "$temporary/duplicate-target" \
        --output "$temporary/should-not-exist-duplicate-target.json"; then
    echo "duplicate target entity mutant unexpectedly passed" >&2
    exit 1
fi

if python3 "$tool" verify "$@" --manifest-dir "$stale_inventory" \
        --certificate "$temporary/certificate.json"; then
    echo "wrong inventory provenance mutant unexpectedly passed" >&2
    exit 1
fi
if python3 "$tool" verify "$@" \
        --expected-kernel "0000000000000000000000000000000000000000" \
        --certificate "$temporary/certificate.json"; then
    echo "wrong kernel provenance mutant unexpectedly passed" >&2
    exit 1
fi

python3 "$mutator" legacy \
    --certificate "$legacy_certificate" \
    --manifest "$legacy_manifest" \
    --results "$results"

for mutant in "$temporary"/certificate-*.json; do
    set -- "$@" --certificate "$mutant"
done
python3 "$tool" reject "$@"

printf '%s\n' \
    'WHOLE_IMAGE_KOPERATION_PROOF_MUTANTS_PASS missing duplicate native-trace stale-obligation coherent-drift wrong-entity wrong-inventory wrong-kernel'
