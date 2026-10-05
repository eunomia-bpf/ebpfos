#!/bin/sh
# SPDX-License-Identifier: GPL-2.0
# Composed-BusyBox differentials: every selected-composition shape under real KVM.
#
# For each row of tools/difftest/composed-shapes.tsv this boots the composed
# image with that shape's admitted provider objects and requires BusyBox to
# produce identical output to native execution: first_divergence=-1, no
# fallbacks, and COMPOSED_GUEST_EXIT 0.  The C++ pipeline produces the lifted
# providers; the shape's selected object set comes from a peer-produced result
# tarball and the objects themselves from the shared real-provider directory.
# Adding a passing shape means adding a manifest row, not editing this script.
#
# Sequential by design: each shape boots the same composed image.
# KVM is required.
#
# Env overrides: DIFFTEST_BUILD, COMPOSED_IMAGE, COMPOSED_PROVIDERS,
#                DIFFTEST_RUN, DIFFTEST_SHAPES (replace all rows' selections)
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
root=$(CDPATH='' cd -- "$here/../.." && pwd)
cd "$root"
manifest=${DIFFTEST_COMPOSED_MANIFEST:-"$here/composed-shapes.tsv"}
build=${DIFFTEST_BUILD:-"$root/.build/kernel-x86_64"}
image=${COMPOSED_IMAGE:-"$root/.build/lk-component-linker/bundle/image.bzImage"}
providers=${COMPOSED_PROVIDERS:-"$root/.build/tools/s-composed-call/rootfs/providers"}
stamp=$(date -u +%Y%m%dT%H%M%SZ)
run=${DIFFTEST_RUN:-"$root/results/omp-composed-differentials-$stamp"}

test -r /dev/kvm || { echo "DIFTTEST_COMPOSED_FAIL no /dev/kvm" >&2; exit 1; }
test -r "$manifest" || { echo "no manifest: $manifest" >&2; exit 1; }
test -f "$image" || { echo "no composed image: $image" >&2; exit 1; }
test -d "$providers" || { echo "no provider dir: $providers" >&2; exit 1; }
mkdir -p "$run"

failed=0
rows="$run/rows"
grep -v '^#' "$manifest" | grep -v '^[[:space:]]*$' > "$rows"
while IFS='	' read -r name tarball selection objects; do
	[ -n "${name:-}" ] || continue
	tar="$root/results/$tarball"
	if [ ! -f "$tar" ]; then
		echo "DIFTTEST_COMPOSED_FAIL $name: missing tarball results/$tarball"
		failed=1
		continue
	fi
	work="$run/$name"
	rm -rf "$work"
	mkdir -p "$work/extract"
	tar xzf "$tar" -C "$work/extract"
	sel=$(find "$work/extract" -type d -path "*/$selection" | head -1)
	if [ ! -d "$sel" ]; then
		echo "DIFTTEST_COMPOSED_FAIL $name: no selection $selection in $tarball"
		failed=1
		continue
	fi
	got=$(ls "$sel"/*.o 2>/dev/null | wc -l)
	if [ "$got" -ne "$objects" ]; then
		echo "DIFTTEST_COMPOSED_FAIL $name: selection has $got objects, manifest says $objects"
		failed=1
		continue
	fi
	real="$work/objects"
	mkdir -p "$real"
	missing=0
	for object in "$sel"/*.o; do
		base=$(basename "$object")
		if [ ! -f "$providers/$base" ]; then
			echo "DIFTTEST_COMPOSED_FAIL $name: provider $base not in $providers"
			missing=1
			continue
		fi
		cp "$providers/$base" "$real/$base"
	done
	[ "$missing" -eq 0 ] || { failed=1; continue; }
	# The composed guest log is the differential evidence.
	if sh "$root/experiments/m2-busybox-set/run-composed-kvm.sh" \
		"$image" "$real" "$work/guest" > "$work/driver.log" 2>&1; then
		result=$(grep -aoE 'COMPOSED_RESULT selected=[0-9]+ substituted=[0-9]+ exercised=[0-9]+ compiled_calls=[0-9]+ fallbacks=[0-9]+ native_imports=[0-9]+ trace_calls=[0-9]+ native_trace_calls=[0-9]+ share=[0-9.]+ first_divergence=[-0-9]+' "$work/guest/console.log" 2>/dev/null | head -1)
		if [ -z "$result" ]; then
			echo "DIFTTEST_COMPOSED_FAIL $name: no COMPOSED_RESULT"
			failed=1
			continue
		fi
		case "$result" in
		*"first_divergence=-1"*) : ;;
		*) echo "DIFTTEST_COMPOSED_FAIL $name: $result"; failed=1; continue ;;
		esac
		case "$result" in
		*"fallbacks=0"*) : ;;
		*) echo "DIFTTEST_COMPOSED_FAIL $name: $result"; failed=1; continue ;;
		esac
		if ! grep -aq 'COMPOSED_GUEST_EXIT 0' "$work/guest/console.log"; then
			echo "DIFTTEST_COMPOSED_FAIL $name: no COMPOSED_GUEST_EXIT 0"
			failed=1
			continue
		fi
		echo "DIFTTEST_COMPOSED_OK $name $result"
	else
		echo "DIFTTEST_COMPOSED_FAIL $name: driver exit $?"
		failed=1
	fi
done < "$rows"

if [ "$failed" -eq 0 ]; then
	echo "DIFTTEST_COMPOSED_PASS shapes=$(grep -c '^[^#]' "$rows") run=$run"
fi
exit "$failed"
