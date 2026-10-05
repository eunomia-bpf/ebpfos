#!/usr/bin/env python3
"""Project exact-image field candidates onto single-owner cut programs.

The output is discovery input, not a verifier write grant. An exact writer
function and source match identifies a candidate component only when all
matched fields name that same component.
"""

import argparse
from collections import Counter, defaultdict
import csv


FIELDS = ("id", "function", "program_type", "component", "type_btf_id",
          "type_version", "field", "offset", "size")


def program_fields(coverage, declarations, excluded=None):
    if excluded is None:
        excluded = Counter()
    writers = defaultdict(list)
    for row in declarations:
        for function in row["writer_functions"].split(","):
            writers[(function, row["writer_source"])].append(row)
    for program in coverage:
        if program["bpf_codegen"] != "pass":
            continue
        source = program["source"].removeprefix("kernel-src/")
        matches = writers.get((program["function"], source), ())
        owners = {row["component"] for row in matches}
        if len(owners) > 1:
            excluded["multiple_components"] += 1
            continue
        for row in matches:
            yield tuple([program["id"], program["function"]] +
                        [row[key] for key in FIELDS[2:]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coverage", required=True)
    parser.add_argument("--declarations", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    with open(args.coverage, newline="") as stream:
        coverage = list(csv.DictReader(stream, delimiter="\t"))
    with open(args.declarations, newline="") as stream:
        declarations = list(csv.DictReader(stream, delimiter="\t"))
    excluded = Counter()
    rows = sorted(set(program_fields(coverage, declarations, excluded)), key=lambda row:
                  (int(row[0]), row[3], row[4], int(row[7]), row[6]))
    with open(args.out, "w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(rows)
    print(f"programs={len({row[0] for row in rows})} fields={len(rows)} "
          f"multiple_components={excluded['multiple_components']}")


if __name__ == "__main__":
    main()
