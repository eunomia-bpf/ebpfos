#!/usr/bin/env python3
"""Select source-body fallbacks from stock-verifier native-call denials.

The first step reads each rejected cut unit's own guest case, not a global
substring search over the batch. The second step keeps only callees whose
source closures clear the same image's x86 preflight when all denied imports
are retained. No symbol names are built into this selection.
"""

import argparse
import csv
from pathlib import Path
import re


DENIED = re.compile(r"calling kernel function ([^\s]+) is not allowed")


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def case_text(log, ident):
    marker = f"F_CASE_BEGIN {ident}__unit__closure"
    start = log.find(marker)
    if start < 0:
        raise ValueError(f"missing guest case {marker}")
    end = log.find(f"F_CASE_END {ident}__unit__closure", start)
    if end < 0:
        end = log.find("F_CASE_BEGIN ", start + len(marker))
    return log[start:end if end >= 0 else len(log)]


def list_denied(coverage, output):
    logs = {}
    names = set()
    rejected = 0
    for row in rows(coverage):
        if row["first_failure"] != "verifier_pointer_type":
            continue
        evidence = Path(row["evidence"].split(";")[-1])
        if evidence not in logs:
            logs[evidence] = evidence.read_text(errors="replace")
        match = DENIED.search(case_text(logs[evidence], row["id"]))
        if match:
            rejected += 1
            names.add(match.group(1))
    output.write_text("".join(name + "\n" for name in sorted(names)))
    print(f"denied_pointer_roots={rejected} distinct_callees={len(names)}")


def preflight_safe(denied, inventory, preflight, output):
    functions = {}
    ambiguous = set()
    for row in rows(inventory):
        name = row["function"]
        if name in functions:
            ambiguous.add(name)
        functions[name] = row["id"]
    blocked = {row["id"] for row in rows(preflight)}
    names = denied.read_text().splitlines()
    if len(names) != len(set(names)):
        raise ValueError("duplicate denied callee")
    unresolved = sorted(name for name in names
                        if name not in functions or name in ambiguous)
    if unresolved:
        raise ValueError(f"denied callees without a unique source body: {unresolved[:8]}")
    safe = sorted(name for name in names if functions[name] not in blocked)
    output.write_text("".join(name + "\n" for name in safe))
    print(f"denied_callees={len(names)} preflight_safe={len(safe)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="action", required=True)
    first = subcommands.add_parser("list")
    first.add_argument("coverage", type=Path)
    first.add_argument("output", type=Path)
    second = subcommands.add_parser("preflight-safe")
    second.add_argument("denied", type=Path)
    second.add_argument("inventory", type=Path)
    second.add_argument("preflight", type=Path)
    second.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.action == "list":
        list_denied(args.coverage, args.output)
    else:
        preflight_safe(args.denied, args.inventory, args.preflight,
                       args.output)


if __name__ == "__main__":
    main()
