#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Layer-4 inline-asm coverage against the KOperation lowering table.

The KOperation lowering table (`experiments/p-planner/x86-asm-table.tsv`,
lane P) is built from **inline** asm in C sources, so the correct coordinate
for coverage is the inline-asm inventory (`inline-asm.tsv` for `arch/x86`,
`nonarch-inline-asm.tsv` for the rest of the kernel image), not the `.S`
inventory: a whole `.S` routine is not a KOperation form.

Both sides are reduced to x86 **mnemonics** (first token of each instruction,
assembler prefixes stripped, labels/directives/comments skipped), so a source
site is compared with a table that spells operands as `$0,$1`.

Writes:
  form-coverage.tsv      mnemonic, class, inline_sites, inline_files,
                         in_lowering_table
  SUMMARY-form-coverage.md

Run:  python3 experiments/a-asm/form-coverage.py
"""

from pathlib import Path
import base64
import csv
import os
import re
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = str(next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file()))
OUT_DIR = HERE
TABLE = os.path.join(ROOT, "experiments", "p-planner", "x86-asm-table.tsv")

PREFIXES = {"lock", "rep", "repe", "repne", "repz", "repnz", "bnd", "notrack",
            "data16", "data32", "addr16", "addr32", "rex", "rex.w"}
TOKEN_RE = re.compile(r"^[a-z][a-z0-9]*$")
LABEL_RE = re.compile(r"^([0-9A-Za-z_.$]+):\s*(.*)$")


def mnemonic(text):
    """Leading x86 mnemonic of the first instruction in `text`, or None.

    Labels (`NNN:` / `name:`) are stripped first so label text is not taken
    for a mnemonic; directives (`.…`), comments and assembler prefixes are
    skipped.
    """
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line[0] in ".#/*":
            continue
        while True:
            m = LABEL_RE.match(line)
            if not m:
                break
            line = m.group(2).strip()
            if not line:
                break
        if not line or line[0] in ".#/*":
            continue
        for tok in line.replace(",", " ").split():
            t = tok.lower()
            if t in PREFIXES:
                continue
            if TOKEN_RE.match(t):
                return t
            break
    return None


def iter_mnemonics(text):
    """Every instruction mnemonic in a multi-instruction block."""
    for line in text.splitlines():
        mn = mnemonic(line)
        if mn:
            yield mn


def load_inline():
    """(sites, files, classes, sources) from the inline-asm inventory."""
    sites = Counter()
    files = defaultdict(set)
    classes = defaultdict(set)
    sources = []
    for name in ("inline-asm.tsv", "nonarch-inline-asm.tsv"):
        path = os.path.join(OUT_DIR, name)
        if not os.path.exists(path):
            raise SystemExit(f"form-coverage: inventory missing: {path}")
        sources.append(name)
        with open(path) as fh:
            for row in csv.DictReader(fh, delimiter="\t"):
                form = base64.b64decode(row["form_b64"]).decode("utf-8",
                                                                "replace")
                mn = mnemonic(form)
                if not mn:
                    continue
                sites[mn] += 1
                files[mn].add(row["path"])
                classes[mn].add(row["class"])
    return sites, files, classes, sources


def load_table():
    """(mnemonics, row_count) from the KOperation lowering table."""
    if not os.path.exists(TABLE):
        raise SystemExit(f"form-coverage: lowering table missing: {TABLE}")
    out = set()
    n = 0
    with open(TABLE) as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            n += 1
            blob = base64.b64decode(row["asm_or_intrinsic_b64"]).decode(
                "utf-8", "replace")
            out.update(iter_mnemonics(blob))
    return out, n


def main():
    sites, files, classes, sources = load_inline()
    table_mn, table_rows = load_table()
    have_table = bool(table_mn)

    rows = []
    for mn in sorted(sites):
        cls = "/".join(sorted(classes[mn]))
        cov = "yes" if mn in table_mn else "no" if have_table else "?"
        rows.append((mn, cls, sites[mn], len(files[mn]), cov))

    with open(os.path.join(OUT_DIR, "form-coverage.tsv"), "w") as fh:
        fh.write("mnemonic\tclass\tinline_sites\tinline_files\t"
                 "in_lowering_table\n")
        for r in rows:
            fh.write("\t".join(str(x) for x in r) + "\n")

    missing = [r for r in rows if r[4] == "no"]
    covered = [r for r in rows if r[4] == "yes"]
    total_sites = sum(r[2] for r in rows)
    missing_sites = sum(r[2] for r in missing)
    covered_sites = sum(r[2] for r in covered)

    # per-class coverage
    per_class = defaultdict(lambda: [0, 0, 0, 0])  # cov_mn, miss_mn, cov_s, miss_s
    for mn, cls, n_sites, _nf, cov in rows:
        key = cls.split("/")[0]
        i = 0 if cov == "yes" else 1
        per_class[key][i] += 1
        per_class[key][2 + i] += n_sites

    with open(os.path.join(OUT_DIR, "SUMMARY-form-coverage.md"), "w") as fh:
        fh.write("# Layer-4 inline-asm coverage vs the KOperation table\n\n")
        fh.write(f"Inventory: {', '.join(f'`{s}`' for s in sources)} "
                 f"(inline asm only; a whole `.S` routine is not a "
                 f"KOperation form).\n")
        fh.write(f"Lowering table: `experiments/p-planner/x86-asm-table.tsv` "
                 f"({table_rows} rows, {len(table_mn)} distinct mnemonics).\n\n")
        fh.write(f"- distinct inline-asm mnemonics: **{len(rows)}**\n")
        fh.write(f"- in the lowering table: **{len(covered)}** "
                 f"mnemonics / {covered_sites} sites\n")
        pct = 100 * missing_sites // total_sites if total_sites else 0
        fh.write(f"- absent from the lowering table: **{len(missing)}** "
                 f"mnemonics / {missing_sites} of {total_sites} sites "
                 f"({pct}%)\n\n")
        fh.write("Absent means no inline-asm form in P's table names the "
                 "mnemonic; it may still be an import (barrier, memory "
                 "clobber), a whole `.S` routine, or unmapped.\n\n")
        table_only = sorted(table_mn - set(sites))
        s_forms = set()
        for tsv in ("s-directives.tsv", "nonarch-s-directives.tsv"):
            with open(os.path.join(OUT_DIR, tsv)) as tf:
                for r in csv.DictReader(tf, delimiter="\t"):
                    s_forms.add(r["form"])
        in_s = [m for m in table_only if m in s_forms]
        nowhere = [m for m in table_only if m not in s_forms]
        fh.write(f"Reverse direction: {len(table_only)} of {len(table_mn)} "
                 f"table mnemonics lead no inline-asm site.  They are not "
                 f"'multi-instruction only' (each leads a table row); they are "
                 f"forms the inline corpus does not contain — "
                 f"{len(in_s)} on the `.S` surface "
                 f"(`{'`, `'.join(in_s)}`) and {len(nowhere)} on neither "
                 f"surface (`{'`, `'.join(nowhere)}`).\n\n")
        fh.write("## Coverage by class\n\n")
        fh.write("| class | covered mnemonics | missing mnemonics | "
                 "covered sites | missing sites |\n")
        fh.write("|---|---:|---:|---:|---:|\n")
        for cls in sorted(per_class):
            cm, mm, cs, ms = per_class[cls]
            fh.write(f"| {cls} | {cm} | {mm} | {cs} | {ms} |\n")
        fh.write("\n## Mnemonics absent from the lowering table\n\n")
        fh.write("| mnemonic | class | sites | files |\n|---|---|---:|---:|\n")
        for mn, cls, n_sites, nf, _ in sorted(
                missing, key=lambda r: (-r[2], r[0])):
            fh.write(f"| `{mn}` | {cls} | {n_sites} | {nf} |\n")

    print(f"inline_mnemonics={len(rows)} covered={len(covered)} "
          f"missing={len(missing)} missing_sites={missing_sites}/{total_sites}")
    print("wrote form-coverage.tsv, SUMMARY-form-coverage.md")


if __name__ == "__main__":
    main()
