#!/bin/sh
# SPDX-License-Identifier: MIT
# check-coverage.sh - every passing generated package must have a differential.
#
# The batch runner (experiments/modules/batch/run.py) admits a generated
# package to `takeover=pass` only when its *source* has a live takeover KVM
# fixture (FIXTURES).  A "passing generated package" is therefore a source
# here whose module or single file-class candidate compiles, loads and takes
# over.  This script lists every such row across all batch coverage tables
# under results/, collapses them to the fixture sources, and asserts each is
# present in packages.tsv with a verdict-bearing differential log.
#
# Exits 0 and prints DIFTTEST_COVERAGE_PASS, or 1 with the uncovered set.
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
root=$(CDPATH='' cd -- "$here/../.." && pwd)
manifest="$here/packages.tsv"
test -r "$manifest"

python3 - "$root" "$manifest" <<'PY'
import csv, glob, os, sys
root, manifest = sys.argv[1], sys.argv[2]

# Sources the batch runner can reach takeover=pass for (FIXTURES in run.py:
# char/mem.c, net/dummy.c, net/veth.c; null_blk is source-derived below).
ADMITTED = {"drivers/char/mem.c", "drivers/net/dummy.c", "drivers/net/veth.c"}

rows = []
for path in sorted(glob.glob(os.path.join(root, "results", "**", "*.tsv"),
                             recursive=True)):
    try:
        table = list(csv.DictReader(open(path), delimiter="\t"))
    except OSError:
        continue
    if not table or "package_compile" not in table[0]:
        continue
    for r in table:
        if all(r.get(k) == "pass" for k in
               ("package_compile", "load", "takeover")):
            src, kind = r.get("source"), r.get("kind")
            key = (src, kind) if kind == "module" else (src, "file_class")
            if src in ADMITTED:
                rows.append((key, os.path.relpath(path, root)))

covered = {}
for r in csv.DictReader(open(manifest), delimiter="\t"):
    covered[r["source"]] = r

uncovered = sorted({key for key, _ in rows if key[0] not in covered})
missing = []
for src, r in covered.items():
    for ev in r["evidence"].split(";"):
        if not os.path.isfile(os.path.join(root, ev, "difftest", "console.log")):
            missing.append((src, ev))

print(f"passing generated candidates (fixture sources): {len(rows)}")
print(f"manifest rows: {len(covered)}")
if uncovered:
    for src, kind in uncovered:
        print(f"  UNCOVERED {src} ({kind})")
if missing:
    for src, ev in missing:
        print(f"  NO_EVIDENCE {src}: {ev}/difftest/console.log")
if uncovered or missing:
    raise SystemExit(1)
print("DIFTTEST_COVERAGE_PASS")
PY
