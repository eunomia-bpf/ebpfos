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
    parser.add_argument("--guest-log", type=Path, action="append", default=[])
    parser.add_argument("--guest-dir", type=Path,
                        help="directory containing numbered guest batches")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    paths = list(args.guest_log)
    if args.guest_dir:
        paths.extend(sorted(args.guest_dir.glob("*/guest.log")))
    if not paths:
        parser.error("provide --guest-log or --guest-dir")
    cases = {}
    for path in paths:
        cases.update(guest_results(path.read_text(errors="replace")))

    rows = []
    for row in csv.DictReader(args.coverage.open(), delimiter="\t"):
        if row["first_failure"] != "verifier_invalid_access":
            continue
        detail = cases.get(row["id"], "")
        failures = list(re.finditer(
            r"R(\d+) invalid mem access '([^']+)'", detail))
        if not failures:
            bounds = re.search(r"invalid access to map value, value_size=\d+"
                               r" off=\d+ size=\d+", detail)
            kind = "map_value_bounds" if bounds else "unmatched_diagnostic"
            rows.append((row["id"], row["function"], "", kind, "no"))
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
