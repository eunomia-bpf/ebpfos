#!/usr/bin/env python3
"""Match first unknown-opcode failures to the saved whole-kernel guest logs."""

import argparse
import csv
from pathlib import Path
import re


CASE = re.compile(r"F_CASE_BEGIN (\d+)__unit__closure")
OBJECT = re.compile(r"^OBJECT /objects/(\d+)__unit__closure\.o")
OPCODE = re.compile(r"unknown opcode ([0-9a-fA-F]+)")


def guest_opcodes(paths, wanted):
    found = {}
    for path in paths:
        current = None
        in_verifier = False
        for number, line in enumerate(path.open(errors="replace"), 1):
            begin = CASE.search(line) or OBJECT.search(line)
            if begin:
                current = begin.group(1)
            if "VERIFIER_LOG_BEGIN" in line:
                in_verifier = True
            elif "VERIFIER_LOG_END" in line:
                in_verifier = False
            elif in_verifier and current in wanted and current not in found:
                match = OPCODE.search(line)
                if match:
                    found[current] = (match.group(1).lower(), f"{path}:{number}")
            if "F_CASE_END " in line:
                current = None
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True,
                        help="whole-kernel result directory")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    output = []
    for coverage in sorted(args.root.glob("*/coverage.tsv")):
        unit = coverage.parent.name
        if "-pre-" in unit:
            continue
        rows = [row for row in csv.DictReader(coverage.open(), delimiter="\t")
                if row["first_failure"] == "verifier_unknown_opcode"]
        if not rows:
            continue
        logs = sorted((coverage.parent / "guests").glob("*/guest.log"))
        found = guest_opcodes(logs, {row["id"] for row in rows})
        missing = {row["id"] for row in rows} - found.keys()
        if missing:
            parser.error(f"{unit}: no opcode in guest log for {len(missing)} rows")
        for row in rows:
            opcode, evidence = found[row["id"]]
            output.append((unit, row["id"], row["function"], opcode,
                           row["indirect_calls"], evidence))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("link_unit", "id", "function", "opcode",
                         "indirect_calls", "guest_log_line"))
        writer.writerows(output)


if __name__ == "__main__":
    main()
