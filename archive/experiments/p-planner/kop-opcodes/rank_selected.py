#!/usr/bin/env python3
"""Rank selected machine opcodes by executed roots stopped at their function.

This is an opportunity bound, not a prediction of codegen or admission: an
individual root can have other unlifted forms after the listed opcode.
"""

import argparse
import csv
from collections import defaultdict
from pathlib import Path


def read_tsv(path, required):
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(f"{path}: missing columns {sorted(required - set(reader.fieldnames or []))}")
        return list(reader)


def rank(coverage, preflight, selected):
    roots = {row["id"] for row in coverage}
    first_reasons = defaultdict(set)
    self_roots = defaultdict(set)
    for row in preflight:
        if row["id"] not in roots:
            continue
        function = row["reason_function"]
        first_reasons[function].add(row["id"])
        if row["id"] == row["reason_id"]:
            self_roots[function].add(row["id"])
    rows = []
    for item in selected:
        function = item["function"]
        original = int(item["original_sites"])
        live = int(item["selected_sites"])
        if original < 0 or live < 0 or live > original:
            raise ValueError(f"invalid site counts for {function}:{item['mc_opcode']}")
        first = len(first_reasons[function])
        rows.append({
            "reason_function": function,
            "mc_opcode": item["mc_opcode"],
            "original_sites": original,
            "selected_sites": live,
            "first_reason_roots": first,
            "opcode_upper_bound": first if live else 0,
            "self_roots": len(self_roots[function]),
        })
    return sorted(rows, key=lambda row: (-row["opcode_upper_bound"],
                                         row["reason_function"], row["mc_opcode"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coverage", type=Path, required=True)
    parser.add_argument("--preflight", type=Path, required=True)
    parser.add_argument("--selected-opcodes", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows = rank(
        read_tsv(args.coverage, {"id"}),
        read_tsv(args.preflight, {"id", "reason_id", "reason_function"}),
        read_tsv(args.selected_opcodes,
                 {"function", "mc_opcode", "original_sites", "selected_sites"}),
    )
    fieldnames = ("reason_function", "mc_opcode", "original_sites",
                  "selected_sites", "first_reason_roots", "opcode_upper_bound",
                  "self_roots")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    live_functions = {row["reason_function"] for row in rows
                      if row["selected_sites"]}
    first = {row["reason_function"]: row["first_reason_roots"] for row in rows}
    print(f"live_opcode_functions={len(live_functions)} "
          f"first_reason_root_upper_bound={sum(first[name] for name in live_functions)}")


if __name__ == "__main__":
    main()
