#!/usr/bin/env python3
"""Select source-bearing providers for static composition and reverification."""

import argparse
import csv
from collections import Counter
from pathlib import Path


def read(path):
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        return reader.fieldnames, list(reader)


def write(path, fields, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def select(coverage, load, audit, targets):
    admitted = {row["id"] for row in load if row["verified"] == "pass"}
    retained = {row["id"]: row["function"] for row in audit
                if row["status"] == "source_body"}
    names = Counter(row["function"] for row in coverage)
    providers = [dict(row, verified="pass") for row in coverage
                 if row["bpf_codegen"] == "pass" and row["id"] in admitted
                 and retained.get(row["id"]) == row["function"]
                 and names[row["function"]] == 1]
    exports = {row["function"] for row in providers}
    return providers, [row for row in targets if row["callee"] in exports]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("coverage", "load", "source-audit", "targets",
                 "coverage-out", "targets-out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    fields, coverage = read(args.coverage)
    _, load = read(args.load)
    _, audit = read(args.source_audit)
    target_fields, targets = read(args.targets)
    providers, bound = select(coverage, load, audit, targets)
    write(args.coverage_out, fields, providers)
    write(args.targets_out, target_fields, bound)
    print(f"source_providers={len(providers)} targets={len(bound)} "
          f"probe_or_unadmitted_targets={len(targets) - len(bound)}")


if __name__ == "__main__":
    main()
