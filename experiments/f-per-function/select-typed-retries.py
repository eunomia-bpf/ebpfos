#!/usr/bin/env python3
"""Select synthetic-entry pointer failures for the generic typed BTF retry.

The output is passed as F_DUAL_FUNCTIONS with F_DUAL_ENTRY=1. Selection uses
the preceding matching-image coverage, so every retry keeps its control row.
"""
import argparse
import csv
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("coverage", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    failures = {"verifier_invalid_access", "verifier_pointer_type"}
    selected = set()
    with args.coverage.open(newline="") as source:
        for row in csv.DictReader(source, delimiter="\t"):
            if row["bpf_codegen"] != "pass" or row["first_failure"] not in failures:
                continue
            selected.add(row["function"])
    args.output.write_text("".join(name + "\n" for name in sorted(selected)))
    print(f"typed-entry retries: {len(selected)}")


if __name__ == "__main__":
    main()
