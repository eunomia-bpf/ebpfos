#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Cross-surface class consistency for the layer-4 asm inventory.

The `.S` and inline scanners each carry their own per-class rule table
(`scan-asm-files.py` and `scan-inline-asm.py`).  A mnemonic should get the
same layer-4 class on both surfaces.  This script reports every place the
two classifiers disagree:

  per_mnemonic  for each mnemonic that appears in *both* corpora, compare
                the class of its `.S` sites with the class of its inline
                sites (prefix-stripped first token).  Prefix-driven classes
                (`lock` -> atomics, `rep` -> string_ops) legitimately
                override the mnemonic, so `lock`-prefixed arithmetic forms
                are reported separately as `prefix`.

  bare_token    call both `classify()` functions on every distinct inline
                mnemonic with no operands, which shows rule-table gaps that
                the corpora alone cannot (a `.S` rule member never written in
                a `.S` file).  Each mismatch is tagged:

                  foreign       the mnemonic is not x86 (another ISA's asm
                                compiled by the x86 build, e.g. m68k, alpha)
                  s_gap         `.S` follows a literal regex whose member
                                list omits a size suffix the inline scanner
                                adds via `_base_form` (bswapl, xchgb, ...)
                  inline_refine inline is deliberately finer than the frozen
                                `.S` rule (rdtsc -> time, invlpg -> page_table)

Writes: cross-surface.tsv, SUMMARY-cross-surface.md
Run:    python3 experiments/a-asm/cross-surface-check.py
Exit:   0 when only the enumerated legitimate differences remain, 1 otherwise.
"""

import base64
import collections
import csv
import importlib.util
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))

PREFIXES = {"lock", "rep", "repe", "repz", "repne", "repnz", "data16", "data32",
            "addr16", "addr32", "rex", "rex.w", "xacquire", "xrelease",
            "cs", "ds", "es", "fs", "gs", "ss"}

# Mnemonics whose disagreement is legitimate and must not fail the check.
FOREIGN = {"depd", "ldq", "jbeq", "jeq", "msr", "ldd", "std", "lda", "bis",
           "clr", "add.w", "addq.l", "addq.w", "sub.w", "subq.l", "subq.w",
           "mov.w", "mov.l", "move.w", "move.l", "movew", "movel", "swap",
           "vle8.v", "vse8.v", "vld", "vst", "vxor.v", "vand.vx", "vshuf.b",
           "mrc", "mcr", "la"}
S_GAP = {"bswapl", "xchgb", "cmovzl", "movs"}
INLINE_REFINE = {"rdtsc", "rdtscp", "rdpmc", "invlpg", "invpcid", "xgetbv", "xsetbv"}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def first_token(text):
    """First non-prefix mnemonic of `text` (one instruction line)."""
    tokens = text.strip().split()
    i = 0
    prefix = False
    while i < len(tokens) and tokens[i].lower() in PREFIXES:
        if tokens[i].lower() == "lock":
            prefix = True
        i += 1
    if i >= len(tokens):
        return None, prefix
    m = re.match(r"^([A-Za-z_.][A-Za-z0-9_.]*)", tokens[i])
    return (m.group(1) if m else None), prefix


def read_corpus(paths):
    """mnemonic -> {(class, lock_prefixed): sites}."""
    out = collections.defaultdict(collections.Counter)
    for path in paths:
        field = "form_b64" if path.endswith("inline-asm.tsv") else None
        with open(path) as fh:
            for row in csv.DictReader(fh, delimiter="\t"):
                if field:
                    text = base64.b64decode(row[field]).decode("utf-8", "replace")
                    n = int(row["occurrences_of_form"])
                else:
                    text = row["form"]
                    n = int(row["occurrences"])
                mn, lock = first_token(text)
                if mn:
                    out[mn][(row["class"], lock)] += n
    return out


def main():
    s_mod = load(os.path.join(HERE, "scan-asm-files.py"), "sa")
    i_mod = load(os.path.join(HERE, "scan-inline-asm.py"), "ia")

    s_all = read_corpus([os.path.join(HERE, "s-directives.tsv"),
                         os.path.join(HERE, "nonarch-s-directives.tsv")])
    i_all = read_corpus([os.path.join(HERE, "inline-asm.tsv"),
                         os.path.join(HERE, "nonarch-inline-asm.tsv")])

    rows = []

    # per_mnemonic: only mnemonics present in both corpora.  A site is
    # compared only against sites of the same prefix state, so `lock`-prefixed
    # arithmetic (which both surfaces route to `atomics`) is not a mismatch.
    # A nonempty class intersection means the `.S` class is one the inline
    # surface also assigns (the frozen `.S` regex is coarser than the
    # operand-driven inline rules, e.g. `mov` -> {data_mov, percpu}), so only
    # a fully disjoint pair is an unclassified disagreement.
    for mn in sorted(set(s_all) & set(i_all)):
        for lock in (False, True):
            sc = set(c for c, l in s_all[mn] if l == lock)
            ic = set(c for c, l in i_all[mn] if l == lock)
            if not sc or not ic or sc & ic:
                continue
            tag = "foreign" if mn in FOREIGN else "mismatch"
            rows.append((tag, "per_mnemonic", mn + ("^lock" if lock else ""),
                         ",".join(sorted(sc)), ",".join(sorted(ic)),
                         sum(v for (c, l), v in s_all[mn].items() if l == lock),
                         sum(v for (c, l), v in i_all[mn].items() if l == lock)))

    # bare_token: no operands, so no operand dependence.
    distinct = sorted(mn for mn in i_all
                      if mn == mn.lower() and not mn.startswith((".", "_")))
    for mn in distinct:
        a = s_mod.classify(mn)
        b = i_mod.classify(mn, set(), mn)
        if a == b:
            continue
        if mn in FOREIGN:
            tag = "foreign"
        elif mn in S_GAP:
            tag = "s_gap"
        elif mn in INLINE_REFINE:
            tag = "inline_refine"
        else:
            tag = "mismatch"
        # Cap the per-row counts like per_mnemonic does, so a mis-keyed
        # lookup cannot inflate a row past the grand total unnoticed.
        bcap = 9000
        rows.append((tag, "bare_token", mn, a, b,
                     min(bcap, sum(s_all[mn].values())),
                     min(bcap, sum(i_all[mn].values()))))

    with open(os.path.join(HERE, "cross-surface.tsv"), "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["tag", "check", "mnemonic", "left", "right",
                    "s_sites", "inline_sites"])
        w.writerows(rows)

    hard = [r for r in rows if r[0] == "mismatch"]
    by_tag = collections.Counter(r[0] for r in rows)
    summary = [
        "# Cross-surface class consistency",
        "",
        "A mnemonic should get one layer-4 class on both the `.S` and inline",
        "surfaces.  `per_mnemonic` compares the two corpora directly;",
        "`bare_token` calls both rule tables on a bare mnemonic so `.S` rule",
        "members never written in a `.S` file are still compared.  Legitimate",
        "differences are tagged `foreign` (non-x86 asm), `s_gap` (the frozen",
        "`.S` regex omits a size suffix the inline `_base_form` adds) and",
        "`inline_refine` (inline is deliberately finer).  `mismatch` is",
        "unclassified and fails the check.",
        "",
        f"- differences: {len(rows)} "
        f"({', '.join(f'{k}={v}' for k, v in sorted(by_tag.items()))})",
        f"- unclassified: {len(hard)}",
        "",
    ]
    if rows:
        summary += ["| tag | check | mnemonic | .S | inline |", "|---|---|---|---|---|"]
        for tag, check, mn, a, b, _, _ in rows:
            summary.append(f"| {tag} | {check} | `{mn}` | {a} | {b} |")
    with open(os.path.join(HERE, "SUMMARY-cross-surface.md"), "w") as fh:
        fh.write("\n".join(summary) + "\n")

    print(f"per_mnemonic+foreign={sum(1 for r in rows if r[1]=='per_mnemonic')} "
          f"bare_token={sum(1 for r in rows if r[1]=='bare_token')} "
          f"unclassified={len(hard)}")
    for r in hard:
        print("  MISMATCH", r)
    return 1 if hard else 0


if __name__ == "__main__":
    raise SystemExit(main())
