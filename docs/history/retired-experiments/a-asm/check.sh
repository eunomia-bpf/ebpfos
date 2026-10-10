#!/bin/sh
# SPDX-License-Identifier: GPL-2.0
# Lane A (layer-4 asm inventory) self-check.  Re-runs the arch scans and both
# analysis scripts, then asserts the three contributor-layer-4 properties:
#   1. every scan reconciles per-class == per-file == grand total;
#   2. the frozen `.S` deliverables are byte-identical to the committed ones;
#   3. the two surfaces agree on every mnemonic except the enumerated
#      legitimate differences (cross-surface-check.py exit 0).
# Prints A_ASM_CHECK_PASS on success.
set -eu
HERE=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
ROOT=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel)
cd "$HERE"
LOG=$(mktemp -d)

fail=0

python3 scan-asm-files.py > "$LOG/s.log" 2>&1 || { echo "FAIL scan-asm-files"; fail=1; }
python3 scan-asm-files.py --whole-tree > "$LOG/swn.log" 2>&1 || { echo "FAIL scan-asm-files --whole-tree"; fail=1; }
python3 scan-inline-asm.py > "$LOG/i.log" 2>&1 || { echo "FAIL scan-inline-asm"; fail=1; }
python3 scan-inline-asm.py --whole-tree > "$LOG/iwn.log" 2>&1 || { echo "FAIL scan-inline-asm --whole-tree"; fail=1; }
grep -q '^RECONCILE' "$LOG/s.log" || { echo "FAIL .S reconcile"; fail=1; }
grep -q '^RECONCILE' "$LOG/i.log" || { echo "FAIL inline reconcile"; fail=1; }

python3 cross-surface-check.py > "$LOG/x.log" 2>&1 || { echo "FAIL cross-surface"; fail=1; }
python3 form-coverage.py > "$LOG/f.log" 2>&1 || { echo "FAIL form-coverage"; fail=1; }

# Every committed deliverable (the twelve scan outputs plus the two
# cross-surface and two form-coverage reports) must be reproduced
# byte-for-byte by the scans/analyses above — run them first, then diff.
for f in s-directives.tsv s-files.tsv SUMMARY-S.md \
         nonarch-s-directives.tsv nonarch-s-files.tsv SUMMARY-nonarch.md \
         inline-asm.tsv inline-asm-summary.tsv SUMMARY-C.md \
         nonarch-inline-asm.tsv nonarch-inline-asm-summary.tsv SUMMARY-nonarch-C.md \
         cross-surface.tsv SUMMARY-cross-surface.md \
         form-coverage.tsv SUMMARY-form-coverage.md; do
    # Compare against HEAD, not the index: a staged-but-uncommitted change
    # would leave `git diff` (index vs worktree) quiet while the committed
    # deliverable drifted.
    if ! git -C "$ROOT" diff --quiet HEAD -- "experiments/a-asm/$f"; then
        # The scans walk the kernel working tree; an uncommitted kernel
        # source edit changes a deliverable without any a-asm change being
        # due, so name that cause instead of a bare drift.
        if [ -n "$(git -C "$ROOT/kernel" status --porcelain -- '*.c' '*.h')" ]; then
            echo "FAIL drift:$f (uncommitted kernel source; scan reads the working tree)"
        else
            echo "FAIL drift:$f"
        fi
        fail=1
    fi
done

python3 - "$HERE" <<'PY' || fail=1
import base64, csv, collections, sys, os
here = sys.argv[1]
order = ["entry", "interrupt", "context_switch", "page_table", "msr",
         "atomics", "barriers", "percpu", "fpu_simd", "io_port", "string_ops",
         "syscall", "time", "crypto", "alu"]

def sc(f):
    d = collections.Counter()
    for r in csv.DictReader(open(os.path.join(here, f)), delimiter="\t"):
        d[r["class"]] += int(r["occurrences"])
    return d

def inl(f):
    d = collections.Counter()
    for r in csv.DictReader(open(os.path.join(here, f)), delimiter="\t"):
        d[r["class"]] += int(r["sites"])
    return d

a, b = sc("s-directives.tsv"), sc("nonarch-s-directives.tsv")
di, ni = inl("inline-asm-summary.tsv"), inl("nonarch-inline-asm-summary.tsv")
grand = sum(a.values()) + sum(b.values()) + sum(di.values()) + sum(ni.values())
prim = sum(a[c] for c in order) + sum(di[c] for c in order)
assert grand == 41483, grand
assert prim == 10595, prim
rows = list(csv.DictReader(open(os.path.join(here, "cross-surface.tsv")),
                           delimiter="\t"))
bad = [r for r in rows if r["tag"] == "mismatch"]
assert not bad, bad

# The difference total and per-tag split are prose in STATUS/SUMMARY, so pin
# them: a rule-table change that silently adds/removes a legitimate
# difference must fail rather than pass the byte-diff with stale prose.
_tags = collections.Counter(r["tag"] for r in rows)
assert len(rows) == 14, len(rows)
assert (_tags["foreign"], _tags["s_gap"], _tags["inline_refine"]) \
    == (3, 4, 7), _tags
_status = open(os.path.join(here, "STATUS.md")).read()
assert "0 unclassified; 14 legitimate differences" in _status

# The byte-diff loop above only proves form-coverage.tsv regenerates
# identically; a byte-stable degradation (e.g. the lowering table losing all
# inline forms) would pass it, so assert the coverage values too.
fc = list(csv.DictReader(open(os.path.join(here, "form-coverage.tsv")),
                         delimiter="\t"))
assert fc, "form-coverage.tsv is empty"
_badcov = [r for r in fc if r["in_lowering_table"] not in ("yes", "no")]
assert not _badcov, _badcov[:3]
_cov = [r for r in fc if r["in_lowering_table"] == "yes"]
_miss = [r for r in fc if r["in_lowering_table"] == "no"]
assert len(_cov) == 37 and sum(int(r["inline_sites"]) for r in _cov) == 996
assert len(_miss) == 449, len(_miss)
assert sum(int(r["inline_sites"]) for r in fc) == 4647

# The reverse-direction split (table forms the inline corpus lacks, and which
# of those are on the `.S` surface instead) is prose in STATUS/SUMMARY; pin
# the counts and the SUMMARY sentence so a corpus change fails loudly.
import importlib.util
_spec = importlib.util.spec_from_file_location(
    "form_coverage", os.path.join(here, "form-coverage.py"))
_fc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_fc)
_tmn, _ = _fc.load_table()
_sites = _fc.load_inline()[0]
_sforms = set()
for _t in ("s-directives.tsv", "nonarch-s-directives.tsv"):
    for _r in csv.DictReader(open(os.path.join(here, _t)), delimiter="\t"):
        _sforms.add(_r["form"])
_only = sorted(_tmn - set(_sites))
_ins = sorted(m for m in _only if m in _sforms)
_now = sorted(m for m in _only if m not in _sforms)
assert _only == ["btq", "btrq", "btsq", "stac", "ud2", "xaddl", "xaddq",
                 "xchgq"], _only
assert _ins == ["btsq", "ud2"], _ins
assert len(_now) == 6, _now
_summ = open(os.path.join(here, "SUMMARY-form-coverage.md")).read()
assert "2 on the `.S` surface" in _summ and "lead no inline-asm site" in _summ
assert "8 of the table's 45 mnemonics lead\n  no inline site" in \
    open(os.path.join(here, "STATUS.md")).read()

# The narrative paragraphs quote per-class and file-count figures the table
# itself does not carry; pin them so a rule/corpus change fails loudly
# instead of leaving prose that contradicts the guarded table.
_st = open(os.path.join(here, "STATUS.md")).read()
assert "non-arch 398 / 35" in _st, "STATUS data_mov/branch prose drifted"
assert "`stack` 1567→1303" in _st, "STATUS stack prose drifted"
assert "`lib/crc/x86` 1\ntemplate + 4 variants" in _st, \
    "STATUS lib/crc/x86 prose drifted"

# The STATUS four-scan table must equal the scans: per-class totals, both
# subtotals and the grand total, column by column.
cols = {"s arch": a, "s non": b, "inline arch": di, "inline non": ni}
table = {}
in_table = False
for line in open(os.path.join(here, "STATUS.md")):
    if line.startswith("| class | .S arch"):
        in_table = True
        continue
    if not in_table:
        continue
    if line.startswith("| **grand total**"):
        gc = [c.strip().strip("*") for c in line.strip().strip("|").split("|")]
        gnums = [int(c) for c in gc[1:]]
        gwant = [sum(cols[k].values()) for k in
                 ("s arch", "s non", "inline arch", "inline non")]
        assert gnums[:4] == gwant, (gnums[:4], gwant)
        assert gnums[4] == sum(gwant) == grand, (gnums[4], grand)
        break
    if line.startswith("| **primitive subtotal**"):
        pc = [c.strip().strip("*") for c in line.strip().strip("|").split("|")]
        pnums = [int(c) for c in pc[1:]]
        pwant = [sum(cols[k][c] for c in order) for k in
                 ("s arch", "s non", "inline arch", "inline non")]
        assert pnums[:4] == pwant, (pnums[:4], pwant)
        assert pnums[4] == sum(pnums[:4]), (pnums[4], sum(pnums[:4]))
        continue
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    if len(cells) != 6 or cells[0].startswith("**") or cells[0] == "class" \
            or cells[0].startswith("---"):
        continue
    table[cells[0]] = [
        0 if c.strip("*").strip() in ("—", "-", "") else int(c.strip("*"))
        for c in cells[1:]]
assert table, "STATUS table not found"
classes = set(a) | set(b) | set(di) | set(ni)
assert set(table) == classes, (set(table) ^ classes)
for cls in sorted(classes):
    want = ([cols["s arch"][cls], cols["s non"][cls],
             cols["inline arch"][cls], cols["inline non"][cls]])
    assert table[cls][:4] == want, (cls, table[cls][:4], want)
    assert table[cls][4] == sum(want), (cls, table[cls][4])
    assert table[cls][4] == sum(v[cls] for v in cols.values()), cls

# The `--whole-tree` per-class tables include foreign+GPU inventoried files;
# the layer-4 CPU surface is the x86 subtotal, which the `s-files.tsv` /
# `nonarch-inline-asm.tsv` ISA markings define.  Guard that split so the
# summary wording cannot drift away from the files it describes.
def isa_split(files_tsv, isa_col, occ_col):
    d = collections.Counter()
    for r in csv.DictReader(open(os.path.join(here, files_tsv)),
                            delimiter="\t"):
        d[r[isa_col]] += int(r[occ_col])
    return d
s_split = isa_split("nonarch-s-files.tsv", "isa", "occurrences")
assert s_split["x86"] + s_split["foreign"] + s_split["gpu"] == sum(b.values())
assert s_split["foreign"] == 1438 and s_split["gpu"] == 3519, s_split
_sS = open(os.path.join(here, "SUMMARY-S.md")).read()
assert "- Files scanned: **148**" in _sS
assert "- Distinct forms: **1809**" in _sS
assert "- Total form occurrences: **23279**" in _sS
_sC = open(os.path.join(here, "SUMMARY-C.md")).read()
assert "| **total** | **1440** | **162** | **936** | |" in _sC
assert "* distinct instruction forms: **936**" in _sC
assert "* classified instruction sites: **1440**" in _sC
_nS = open(os.path.join(here, "SUMMARY-nonarch.md")).read()
assert "- Files scanned: **52**" in _nS
assert "- Distinct forms: **1156**" in _nS
assert "- Total form occurrences: **12008**" in _nS
_nC = open(os.path.join(here, "SUMMARY-nonarch-C.md")).read()
assert "| **total** | **4756** | **132** | **2035** | |" in _nC
assert "* distinct instruction forms: **2035**" in _nC
assert "* classified instruction sites: **4756**" in _nC
for f in ("SUMMARY-nonarch.md", "SUMMARY-nonarch-C.md"):
    txt = open(os.path.join(here, f)).read()
    assert "ISA split" in txt, f
assert "ISA split: `x86` 7051" in open(
    os.path.join(here, "SUMMARY-nonarch.md")).read()
assert "ISA split: x86 2834" in open(
    os.path.join(here, "SUMMARY-nonarch-C.md")).read()
assert "foreign 1902" in open(
    os.path.join(here, "SUMMARY-nonarch-C.md")).read()
assert "gpu 20" in open(
    os.path.join(here, "SUMMARY-nonarch-C.md")).read()
# The inline split is a classification the inline scanner's own `isa_class`
# defines; re-import it (never hand-copy the list) and assert the file split
# equals the pinned subtotals, so a drift between a file list and the summary
# — the defect this guard was added for — fails here rather than silently.
assert "sites (`foreign`)" in _nC and "directories (`gpu`)" in _nC, \
    "SUMMARY-nonarch-C.md method does not name the foreign/gpu tags"
sys.path.insert(0, here)
import importlib.util as _ilu
_s = _ilu.spec_from_file_location(
    "scan_inline", os.path.join(here, "scan-inline-asm.py"))
_m = _ilu.module_from_spec(_s)
_s.loader.exec_module(_m)
i_split = collections.Counter()
for _r in csv.DictReader(
        open(os.path.join(here, "nonarch-inline-asm.tsv")), delimiter="\t"):
    i_split[_m.isa_class(_r["path"])] += 1
assert i_split["x86"] == 2834 and i_split["foreign"] == 1902 \
    and i_split["gpu"] == 20, i_split
assert sum(i_split.values()) == sum(ni.values())
print(f"RECONCILE grand={grand} arch_primitive={prim} "
      f"cross_surface_differences={len(rows)} status_table_classes={len(table)}")
PY

if [ "$fail" -eq 0 ]; then
    echo "A_ASM_CHECK_PASS"
else
    echo "A_ASM_CHECK_FAIL"
fi
rm -rf "$LOG"
exit "$fail"
