#!/usr/bin/env python3
"""Rank bounded cut kfunc registrations using observed guest outcomes."""

import argparse
from collections import Counter
import csv
import re


def rows(path):
    with open(path, newline="") as stream:
        yield from csv.DictReader(stream, delimiter="\t")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bindings")
    parser.add_argument("load_coverage")
    parser.add_argument("decision_table")
    parser.add_argument("output")
    parser.add_argument("--baseline-coverage",
                        help="count only admissions gained over this guest image")
    parser.add_argument("--previous-priority", action="append", default=[],
                        help="retain observed priorities from earlier cut rounds")
    args = parser.parse_args()

    admitted = {row["id"] for row in rows(args.load_coverage)
                if row["verified"] == "pass"}
    if args.baseline_coverage:
        admitted -= {row["id"] for row in rows(args.baseline_coverage)
                     if row["verified"] == "pass"}
    admitted_uses = Counter()
    for row in rows(args.bindings):
        if row["binding"] == "native_candidate" and row["id"] in admitted:
            admitted_uses[row["callee"]] += 1

    denied_uses = Counter()
    for row in rows(args.decision_table):
        if row["cluster"] != "native_kfunc_permission":
            continue
        match = re.search(r"calling kernel function (\S+) is not allowed",
                          row["terminal_message"])
        if match:
            denied_uses[match.group(1)] += 1

    # A later selected variant may no longer call an import that earned an
    # earlier admission. Keep the strongest observed evidence for each name;
    # summing rounds would count the same root more than once.
    for path in args.previous_priority:
        for row in rows(path):
            name = row["symbol"]
            admitted_uses[name] = max(admitted_uses[name], int(row["admitted_roots"]))
            denied_uses[name] = max(denied_uses[name], int(row["denied_roots"]))

    with open(args.output, "w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("symbol", "admitted_roots", "denied_roots"))
        for name in sorted(admitted_uses.keys() | denied_uses.keys()):
            writer.writerow((name, admitted_uses[name], denied_uses[name]))


if __name__ == "__main__":
    main()
