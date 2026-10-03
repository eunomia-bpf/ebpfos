#!/usr/bin/env python3
"""Count a complete set after replaying every root affected by one rule."""

import argparse
import csv
import json
from pathlib import Path


def rows(path):
    with path.open() as stream:
        return {row["id"]: row for row in csv.DictReader(stream, delimiter="\t")}


def counts(entries):
    return {
        "compiled": sum(row["bpf_codegen"] == "pass" for row in entries.values()),
        "verified": sum(row["verified"] == "pass" for row in entries.values()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--control", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--affected", type=Path, required=True)
    args = parser.parse_args()

    baseline = rows(args.baseline)
    control = rows(args.control)
    candidate = rows(args.candidate)
    affected = rows(args.affected)
    if not affected or set(control) != set(candidate) or set(candidate) != set(affected):
        raise ValueError("pilot must cover every affected root in both arms")
    for ident, row in candidate.items():
        if ident not in baseline or row["function"] != baseline[ident]["function"]:
            raise ValueError(f"pilot root {ident} differs from the complete set")
        if control[ident]["function"] != row["function"]:
            raise ValueError(f"control root {ident} differs from candidate")

    merged = dict(baseline)
    merged.update(candidate)
    before, after = counts(baseline), counts(merged)
    print(json.dumps({
        "selected": len(baseline),
        "affected": len(affected),
        "baseline": before,
        "control_pilot": counts(control),
        "candidate_pilot": counts(candidate),
        "merged": after,
        "delta": {key: after[key] - before[key] for key in before},
    }, indent=2))


if __name__ == "__main__":
    main()
