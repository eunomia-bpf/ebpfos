#!/usr/bin/env python3
"""Audit over-limit IR calls in saved BPF codegen failures."""

import argparse
from collections import Counter
import csv
import gzip
from pathlib import Path
import re
import subprocess
import tempfile


FIELDS = ("component", "caller", "kind", "callee", "arguments", "location")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--round", type=Path, required=True)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    units = args.round / "components"
    rows = []
    first_errors = []
    with tempfile.TemporaryDirectory(dir=args.out) as scratch:
        ir = Path(scratch) / "unit.ll"
        for log in sorted(units.rglob("codegen.log")):
            error = log.read_text(errors="replace")
            if "too many arguments" not in error:
                continue
            source = log.parent / "bound.ll.gz"
            with gzip.open(source, "rb") as stream:
                ir.write_bytes(stream.read())
            component = str(log.parent.relative_to(units))
            result = subprocess.run([str(args.audit.resolve()), str(ir), component],
                                    check=True, capture_output=True, text=True)
            for line in result.stdout.splitlines():
                values = line.split("\t")
                if len(values) != len(FIELDS):
                    raise ValueError(f"malformed call ABI row: {line}")
                rows.append(dict(zip(FIELDS, values)))
            match = re.search(
                r"^error: ([^:]+):(\d+):\d+: in function ([^ ]+) [^\n]*?too many arguments",
                error, re.M)
            location = f"{match[1]}:{match[2]}" if match else "-"
            caller = match[3] if match else "-"
            hits = {(row["kind"], row["callee"], row["arguments"])
                    for row in rows if row["component"] == component and
                    row["caller"] == caller and row["location"] == location}
            kind, callee, arguments = next(iter(hits)) if len(hits) == 1 else (
                "unmatched_or_ambiguous", "-", "-")
            first_errors.append((component, caller, location, kind, callee, arguments))
    with (args.out / "overlimit-calls.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with (args.out / "first-errors.tsv").open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("component", "first_error_function", "first_error_location",
                         "call_kind", "callee", "arguments"))
        writer.writerows(first_errors)
    calls = Counter(row["kind"] for row in rows)
    lines = [f"codegen_components\t{len(first_errors)}",
             f"overlimit_calls\t{len(rows)}"]
    lines += [f"{kind}\t{count}" for kind, count in sorted(calls.items())]
    (args.out / "counts.tsv").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
