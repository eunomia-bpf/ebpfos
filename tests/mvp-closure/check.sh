#!/bin/sh
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
matrix="$root/contracts/platform/x86_64-kvm-virtio.mvp.json"
tool="$root/tools/component-gen/mvp_closure.py"
mutator="$root/tests/mvp-closure/mutate.py"
temporary=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-mvp-closure.XXXXXX")
trap 'rm -rf -- "$temporary"' EXIT HUP INT TERM

python3 -m json.tool "$matrix" >/dev/null
python3 "$tool" "$matrix" |
	grep -Fx 'MVP_COMPONENT_CLOSURE closed=0 donor_dependent=10 required=34 unimplemented=24 unknown=0 closure_complete=0'
"$root/tests/mvp-closure/check-native-boundary.sh"
python3 "$mutator" --matrix "$matrix" --output "$temporary"
for mutant in "$temporary"/*.json; do
	if python3 "$tool" "$mutant"; then
		echo "MVP closure mutant unexpectedly passed: $mutant" >&2
		exit 1
	fi
done
printf '%s\n' \
	'MVP_COMPONENT_CLOSURE_MUTANTS_PASS false-closure missing-role native-component-class unknown-placeholder unproved-owner'
