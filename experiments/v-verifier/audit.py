#!/usr/bin/env python3
"""Extract the first loader/verifier failure for one selected coverage table."""

import argparse
import csv
from collections import Counter
from pathlib import Path
import re


CLASSES = {"unresolved_external_btf", "verifier_pointer_type",
           "verifier_invalid_access"}
EXTERN = re.compile(r"failed to find BTF for extern '([^']+)'" )
PROCESSED = re.compile(r"^processed \d+ insns ")


def case_text(log, ident):
    marker = f"F_CASE_BEGIN {ident}__unit__closure"
    start = log.find(marker)
    if start < 0:
        raise ValueError(f"missing {marker}")
    end = log.find(f"F_CASE_END {ident}__unit__closure", start)
    if end < 0:
        # A guest log can lose the end marker while retaining the complete
        # verifier report and the next case. Do not consume the next case.
        end = log.find("F_CASE_BEGIN ", start + len(marker))
        if end < 0:
            end = len(log)
    return log[start:end]


def audit(coverage):
    logs = {}
    with coverage.open(newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    for row in rows:
        if row["first_failure"] not in CLASSES:
            continue
        evidence = row["evidence"].split(";")[-1]
        if evidence not in logs:
            logs[evidence] = Path(evidence).read_text(errors="replace")
        case = case_text(logs[evidence], row["id"])
        if row["first_failure"] == "unresolved_external_btf":
            match = EXTERN.search(case)
            if not match:
                raise ValueError(f"missing extern name for {row['function']}")
            detail = match.group(1)
        else:
            lines = [line.strip() for line in case.splitlines()]
            processed = [i for i, line in enumerate(lines)
                         if PROCESSED.match(line)]
            if not processed:
                # Concurrent guest printk can split the verifier's terminal
                # line. Keep the classified row and point at its raw log
                # instead of inventing a diagnostic from adjacent output.
                if "VERIFIER_LOG_END" in case:
                    yield row["id"], row["function"], row["first_failure"], \
                        "guest output interleaved with verifier log"
                    continue
                raise ValueError(f"missing verifier summary for {row['function']}")
            index = processed[-1] - 1
            while index >= 0 and (not lines[index] or
                                  lines[index].startswith(("old state:", "cur state:"))):
                index -= 1
            detail = lines[index]
        yield row["id"], row["function"], row["first_failure"], detail


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("coverage", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = list(audit(args.coverage))
    with (args.out / "failures.tsv").open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("id", "function", "class", "raw_error"))
        writer.writerows(rows)
    counts = Counter((row[2], row[3]) for row in rows)
    with (args.out / "counts.tsv").open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("class", "raw_error", "functions"))
        writer.writerows((kind, detail, count)
                         for (kind, detail), count in sorted(counts.items()))
    print(" ".join(f"{kind}={sum(row[2] == kind for row in rows)}"
                   for kind in sorted(CLASSES)))


if __name__ == "__main__":
    main()
