#!/bin/sh
# SPDX-License-Identifier: MIT
# check-drivers.sh - the differential drivers must reference live sources.
#
# The char/net/veth drivers list each source path in DIFTTEST_COMPONENT_SRC.
# A removed source (e.g. cmd/ebpfos-sha256.c, dropped in 2edf90a1) leaves the
# driver unable to compile, which only shows up at KVM-run time.  Assert every
# path a driver names exists, and that the driver invokes kvm-run.sh.
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
root=$(CDPATH='' cd -- "$here/../.." && pwd)
failed=0

# The drivers are the manifest's `driver` column, so the checked set cannot
# drift from the coverage manifest.
drivers=$(python3 - "$here/packages.tsv" <<'PY'
import csv, sys
seen = []
for r in csv.DictReader(open(sys.argv[1]), delimiter="\t"):
    if r["driver"] not in seen:
        seen.append(r["driver"])
print("\n".join(seen))
PY
)
if [ -z "$drivers" ]; then
	echo "DRIVER_FAIL no drivers in packages.tsv"
	exit 1
fi

for driver in $drivers; do
	path="$root/$driver"
	if [ ! -r "$path" ]; then
		echo "DRIVER_FAIL missing $driver"
		failed=1
		continue
	fi
	if ! grep -q 'tools/difftest/kvm-run.sh' "$path"; then
		echo "DRIVER_FAIL $driver does not invoke kvm-run.sh"
		failed=1
	fi
	# Source and script inputs the driver names must exist.  `.build/`
	# artifacts, `results/` paths and compiled `.a` archives are
	# runtime-generated (libbpf.a is make-built and gitignored under
	# kernel/tools/bpf/bpftool/), so only committed sources/scripts are
	# checked here.
	for ref in $(
		grep -o '\$ROOT/[A-Za-z0-9_./-]*' "$path" |
			sed 's#^\$ROOT/##' | grep -E '\.(c|h|py|sh)$' || true
	); do
		if [ ! -e "$root/$ref" ]; then
			echo "DRIVER_FAIL $driver references missing $ref"
			failed=1
		fi
	done
done

# A driver must run the component adapter (not linux/buggy) and its declared
# kind must match the manifest rows it serves, so a driver can neither silently
# compare native-against-native nor be wired to the wrong trace kind.
python3 - "$here/packages.tsv" "$root" <<'PY' || failed=1
import csv, os, re, sys
manifest, root = sys.argv[1], sys.argv[2]
by_driver = {}
for r in csv.DictReader(open(manifest), delimiter="\t"):
    by_driver.setdefault(r["driver"], set()).add(r["difftest_kind"])
bad = 0
for driver, kinds in sorted(by_driver.items()):
    path = os.path.join(root, driver)
    if not os.path.isfile(path):
        continue
    text = open(path, encoding="utf-8").read()
    # Require an active assignment, not any mention: a commented-out
    # `# DIFTTEST_GUEST_ADAPTER=component` would leave the guest native.
    if not re.search(r"(?m)^\s*DIFTTEST_GUEST_ADAPTER=component(?:\s|$)",
                     text):
        print(f"DRIVER_FAIL {driver} does not set "
              "DIFTTEST_GUEST_ADAPTER=component")
        bad = 1
    kinds_declared = re.findall(r"(?m)^\s*DIFTTEST_KIND=(\S+)", text)
    if not kinds_declared:
        print(f"DRIVER_FAIL {driver} sets no DIFTTEST_KIND")
        bad = 1
    elif len(set(kinds_declared)) != 1:
        # Multiple assignments make "the" declared kind ambiguous.
        print(f"DRIVER_FAIL {driver} declares multiple DIFTTEST_KIND values "
              f"{sorted(set(kinds_declared))}")
        bad = 1
    elif {kinds_declared[0]} != kinds:
        print(f"DRIVER_FAIL {driver} declares kind {kinds_declared[0]} but the "
              f"manifest expects {sorted(kinds)}")
        bad = 1
raise SystemExit(bad)
PY


[ "$failed" -eq 0 ] && echo "DIFTTEST_DRIVERS_PASS"
exit "$failed"
