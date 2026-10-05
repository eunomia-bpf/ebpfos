#!/bin/sh
# SPDX-License-Identifier: GPL-2.0
# Randomize-differential every passing generated package in tools/difftest.
#
# The manifest tools/difftest/packages.tsv is the single source of truth.
# For each row this: regenerates the fixture package with the current generic
# ops generator (experiments/modules/batch/run.py --generated-packages
# --package-only), asserts the regenerated method mask still equals the row's
# committed mask (generator drift is a failure), then runs the row's driver at
# each seed in its seeds column against the current build.  Adding a passing
# generated package means adding a manifest row, not editing this script.
#
# Sequential by design: the drivers share $build's headers_install.
# KVM is required for the differentials; the regeneration step is host-only.
#
# Env overrides: DIFFTEST_BUILD, DIFFTEST_NOPS, DIFFTEST_RUN, DIFFTEST_SEEDS
# (DIFFTEST_SEEDS replaces the manifest seeds for all rows).
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
root=$(CDPATH='' cd -- "$here/../.." && pwd)
cd "$root"
manifest=${DIFFTEST_MANIFEST:-"$here/packages.tsv"}
build=${DIFFTEST_BUILD:-"$root/.build/kernel-x86_64"}
nops=${DIFFTEST_NOPS:-300}
seeds_override=${DIFFTEST_SEEDS:-}
stamp=$(date -u +%Y%m%dT%H%M%SZ)
run=${DIFFTEST_RUN:-"$root/results/omp-package-differentials-$stamp"}
scratch="$run/build"

[ -r "$manifest" ] || { echo "no manifest: $manifest" >&2; exit 1; }
mkdir -p "$scratch"

echo "# regenerate generated packages with the current generator"
python3 experiments/modules/batch/run.py \
	--run "$scratch/batch" --build "$build" --table "$scratch/batch.tsv" \
	--generated-packages --package-only || {
	echo "DIFTTEST_PACKAGES_FAIL package generation"
	exit 1
}

rows="$scratch/rows"
tail -n +2 "$manifest" > "$rows"
failed=0
while IFS='	' read -r source candidate kind route mask dkind driver evidence mseeds fixture <&3; do
	[ -n "${fixture:-}" ] || continue
	package="$scratch/batch/packages/$fixture/package"
	if [ ! -d "$package" ]; then
		echo "DIFTTEST_PACKAGES_FAIL $fixture: no generated package at $package"
		failed=1
		continue
	fi
	got=$(python3 -c "import json,sys;print(hex(json.load(open(sys.argv[1]))['method_mask']))" \
		"$package/package-plan.json")
	if [ "$got" != "$mask" ]; then
		echo "DIFTTEST_PACKAGES_FAIL $fixture: regenerated mask $got != manifest $mask"
		failed=1
		continue
	fi
	seeds=${seeds_override:-$mseeds}
	for seed in $(echo "$seeds" | tr ',' ' '); do
		out="$run/$fixture-s$seed"
		if M3_RUN="$out" M3_BUILD="$build" M3_SEED="$seed" M3_NOPS="$nops" \
			M3_PACKAGE_DIR="$package" sh "$driver" > "$out.log" 2>&1 < /dev/null \
			&& grep -q "DIFTTEST_KVM_PASS" "$out.log"; then
			echo "DIFTTEST_PACKAGE_PASS $fixture mask=$mask seed=$seed out=$out"
		else
			echo "DIFTTEST_PACKAGES_FAIL $fixture mask=$mask seed=$seed log=$out.log"
			failed=1
		fi
	done
done 3< "$rows"

[ "$failed" -eq 0 ] && echo "DIFTTEST_PACKAGES_PASS run=$run"
exit "$failed"
