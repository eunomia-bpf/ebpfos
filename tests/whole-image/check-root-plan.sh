#!/bin/sh
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
inventory=${WHOLE_IMAGE_OUT:?WHOLE_IMAGE_OUT is required}
plan=${WHOLE_IMAGE_ROOT_PLAN:?WHOLE_IMAGE_ROOT_PLAN is required}
tool="$root/tools/component-gen/whole_image_roots.py"
mutator="$root/tests/whole-image/root-plan-mutants.py"
temporary=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-root-plan.XXXXXX")
trap 'find "$temporary" -depth -type f -delete; find "$temporary" -depth -type d -empty -delete' EXIT HUP INT TERM

if test ! -e "$plan"; then
    python3 "$tool" generate --inventory "$inventory" --plan "$plan"
fi
python3 "$tool" verify --inventory "$inventory" --plan "$plan"

for mutant in ordinary-koperation-forgery missing-source-binding \
    forged-koperation-binding lost-provenance publication-slot-forgery; do
    cp "$plan" "$temporary/$mutant.json"
    python3 "$mutator" "$mutant" "$temporary/$mutant.json"
    if python3 "$tool" verify \
        --inventory "$inventory" --plan "$temporary/$mutant.json"; then
        echo "$mutant root-plan mutant unexpectedly passed" >&2
        exit 1
    fi
done

printf '%s\n' \
    'WHOLE_IMAGE_ROOT_PLAN_MUTANTS_PASS ordinary-koperation-forgery missing-source-binding forged-koperation-binding lost-provenance publication-slot-forgery'
