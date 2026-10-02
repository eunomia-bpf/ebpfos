#!/usr/bin/env python3
"""Audit which earlier E2 dynamic field keys match the planner's exact IR sites."""

import argparse
import collections
import csv
from pathlib import Path

import plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ir", type=Path, required=True)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--dynamic", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    data = plan.read_ir(args.ir, args.inventory)
    measured = plan.dynamics(args.dynamic)
    exact = collections.defaultdict(set)
    same_line = collections.defaultdict(set)
    for source, item in data.items():
        module = Path(source).name
        for fn, cls, field, mode, location, *_ in item["sites"]:
            line = location.rsplit(":", 1)[-1]
            key = (module, fn, cls, field, mode, line)
            exact[key].add(source)
            same_line[(module, fn, cls, mode, line)].add(field)
    counts = collections.Counter()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("module", "function", "struct", "field", "mode", "source_line",
                         "executions", "status", "current_sources", "current_fields_same_line"))
        for key, executions in sorted(measured.items()):
            sources = exact[key]
            nearby = same_line[(key[0], key[1], key[2], key[4], key[5])]
            if len(sources) > 1:
                status = "ambiguous_source"
            elif sources:
                status = "exact_match"
            elif nearby:
                status = "field_changed_same_line"
            else:
                status = "no_same_line_site"
            counts[(status, "keys")] += 1
            counts[(status, "executions")] += executions
            writer.writerow((*key, executions, status, ",".join(sorted(sources)),
                             ",".join(sorted(nearby))))
    for (status, unit), count in sorted(counts.items()):
        print(f"{status}\t{unit}\t{count}")


if __name__ == "__main__":
    main()
