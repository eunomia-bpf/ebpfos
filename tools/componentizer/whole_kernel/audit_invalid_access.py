#!/usr/bin/env python3
"""Extract the failing register state from verifier invalid-access rows."""

import argparse
import csv
from pathlib import Path
import re

from run import guest_results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coverage", type=Path, required=True)
    parser.add_argument("--guest-log", type=Path, action="append", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    cases = {}
    for path in args.guest_log:
        cases.update(guest_results(path.read_text(errors="replace")))

    rows = []
    for row in csv.DictReader(args.coverage.open(), delimiter="\t"):
        if row["first_failure"] != "verifier_invalid_access":
            continue
        detail = cases.get(row["id"], "")
        failures = list(re.finditer(
            r"R(\d+) invalid mem access '([^']+)'", detail))
        if not failures:
            rows.append((row["id"], row["function"], "", "", "no"))
            continue
        failure = failures[-1]
        register = failure.group(1)
        nearby = detail[max(0, failure.start() - 2000):failure.start()]
        # Serial printk may interrupt a verifier line immediately after 0.
        zero_seen = bool(re.search(r"R" + register + r"=0(?![0-9])", nearby))
        rows.append((row["id"], row["function"], "R" + register,
                     failure.group(2), "yes" if zero_seen else "no"))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("id", "function", "failing_register",
                         "verifier_type", "nearby_zero_state"))
        writer.writerows(rows)


if __name__ == "__main__":
    main()
