#!/usr/bin/env python3
"""Find rejected cut roots whose first denied import is an admitted export."""
import argparse
import csv
from pathlib import Path
import re


DENIED = re.compile(r"calling kernel function (\S+) is not allowed")


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coverage", type=Path, required=True)
    parser.add_argument("--load", type=Path, required=True)
    parser.add_argument("--decisions", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    compiled = {row["id"]: row for row in read(args.coverage)}
    admitted = {row["id"] for row in read(args.load)
                if row["verified"] == "pass"}
    exports = {}
    for ident in admitted:
        row = compiled[ident]
        if row["bpf_codegen"] == "pass":
            exports.setdefault(row["function"], []).append(ident)
    frontier = set()
    for row in read(args.decisions):
        if row["cluster"] != "native_kfunc_permission":
            continue
        match = DENIED.search(row["terminal_message"])
        if match and len(exports.get(match.group(1), ())) == 1:
            frontier.add(row["function"])
    args.out.write_text("".join(name + "\n" for name in sorted(frontier)))
    print(f"admitted_exports={len(exports)} retry_roots={len(frontier)}")


if __name__ == "__main__":
    main()
