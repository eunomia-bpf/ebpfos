#!/usr/bin/env python3
"""Attribute canonical preflight stops to their first blocking callee/form."""

import argparse
from collections import Counter
import csv
from pathlib import Path
import runpy
import sys


LANE = Path(__file__).resolve().parent
sys.path.insert(0, str(LANE))
from canonical import selection  # noqa: E402


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    run = args.run
    labels = runpy.run_path(str(LANE / "record-round.py"))
    form_keys = labels["FORM_KEYS"]
    operation_label = labels["operation_label"]
    rules = {tuple(row[key] for key in form_keys): row["lowering"]
             for row in rows(run / "machine-table.tsv")}
    first_form = {}
    with (run / "whole-forms.tsv").open(newline="") as stream:
        for kind, asm, constraints, signature, name, effect, call in csv.reader(
                stream, delimiter="\t"):
            if kind == "module_asm" or kind == "asm" and not asm:
                continue
            if rules.get((kind, asm, constraints, signature, effect, call),
                         "unmapped") == "unmapped":
                first_form.setdefault(name, operation_label(kind, asm))
    names = set(selection()[1])
    inventory = {row["id"]: row["function"]
                 for row in rows(run / "inventory/functions.tsv")}
    totals = Counter()
    own = Counter()
    for row in rows(run / "preflight.tsv"):
        root = inventory[row["id"]]
        if root not in names:
            continue
        callee = row["reason_function"]
        form_class = row["koperation_class"] or first_form.get(callee, "unclassified")
        key = callee, form_class
        totals[key] += 1
        own[key] += root == callee
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("blocking_callee", "roots_blocked", "form_class",
                         "own_body", "callee_only"))
        for (callee, form_class), count in sorted(
                totals.items(), key=lambda item: (-item[1], item[0])):
            writer.writerow((callee, count, form_class, own[callee, form_class],
                             count - own[callee, form_class]))
    print(f"blocked={sum(totals.values())} own_body={sum(own.values())} "
          f"callee_only={sum(totals.values())-sum(own.values())} "
          f"hubs={len(totals)}")


if __name__ == "__main__":
    main()
