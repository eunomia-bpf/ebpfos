#!/bin/sh
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
temporary=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-component-gen.XXXXXX")
trap 'rm -rf -- "$temporary"' EXIT HUP INT TERM

export PYTHONDONTWRITEBYTECODE=1
trusted_policy_hash='sha256:ff90f2d1a696813feba062600d9c833ecb7d6508bab7718aef0a0ec255bb45fb'
contract="$root/contracts/file-provider.json"
policy="$root/contracts/policy/file-provider-admission.json"
tool="$root/tools/component-gen/component_gen.py"

python3 -m json.tool "$root/contracts/schema/component-contract.schema.json" >/dev/null
python3 -m json.tool "$root/contracts/schema/admission-policy.schema.json" >/dev/null
python3 -m json.tool "$root/contracts/schema/runtime-admission-policy.schema.json" >/dev/null
python3 -m json.tool "$contract" >/dev/null
python3 -m json.tool "$policy" >/dev/null
python3 -m json.tool "$root/contracts/policy/file-provider-runtime-production.json" >/dev/null
python3 -m json.tool "$root/contracts/policy/file-provider-runtime-fault-test.json" >/dev/null

python3 "$tool" validate "$contract" \
    --policy "$policy" \
    --expected-policy-hash "$trusted_policy_hash" \
    --source-root "$root"
python3 "$tool" generate "$contract" \
    --policy "$policy" \
    --expected-policy-hash "$trusted_policy_hash" \
    --source-root "$root" \
    --output-dir "$temporary/first"
python3 "$tool" generate "$contract" \
    --policy "$policy" \
    --expected-policy-hash "$trusted_policy_hash" \
    --source-root "$root" \
    --output-dir "$temporary/second"

for artifact in \
    file-provider.file-v1.bpf.o \
    file-provider.file-v2.bpf.o \
    file-provider.file-split-v2.bpf.o \
    file-provider.contract.h \
    file-provider.manifest.json \
    file-provider.load-check.json
do
    cmp "$temporary/first/$artifact" "$temporary/second/$artifact"
done

python3 -m unittest discover -s "$root/tests/component-gen" -p 'test_*.py'
