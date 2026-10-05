#!/usr/bin/env python3
"""Bind M3 program field candidates to an image with the same BTF layout."""

import argparse
from collections import defaultdict
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "discovery"))
from generate import load_btf  # noqa: E402


def rebase(rows, versions):
    by_layout = defaultdict(list)
    for name, entries in versions.items():
        for entry in entries:
            by_layout[(name, entry["version"])].append(entry)
    for row in rows:
        kind, sep, name = row["component"].partition(":")
        if kind != "struct" or not sep:
            continue
        matches = by_layout[(name, row["type_version"])]
        if len(matches) != 1:
            continue
        entry = matches[0]
        field = [member for member in entry["fields"]
                 if member[0] == row["field"] and
                 member[2] == int(row["offset"]) * 8 and not member[3]]
        if len(field) != 1:
            continue
        yield {**row, "type_btf_id": entry["btf_id"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fields", type=Path, required=True)
    parser.add_argument("--btf", type=Path, required=True)
    parser.add_argument("--bpftool", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with args.fields.open(newline="") as stream:
        source = list(csv.DictReader(stream, delimiter="\t"))
    versions, _, _ = load_btf(args.bpftool, args.btf)
    rows = list(rebase(source, versions))
    with args.out.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, source[0], delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"input={len(source)} exact_layout={len(rows)} excluded={len(source)-len(rows)}")


if __name__ == "__main__":
    main()
