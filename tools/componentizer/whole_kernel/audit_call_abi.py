#!/usr/bin/env python3
"""Classify first BPF call-ABI codegen failures in a whole-kernel census."""

import argparse
import csv
from pathlib import Path
import re


FUNCTION = re.compile(r"in function (\S+) \S+ \(([^)]*)\)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    results = []
    for coverage in sorted(args.root.glob("*/coverage.tsv")):
        unit = coverage.parent.name
        if "-pre-" in unit:
            continue
        for row in csv.DictReader(coverage.open(), delimiter="\t"):
            if row["first_failure"] != "bpf_call_abi":
                continue
            log = coverage.parent / "work" / row["id"] / "codegen.log"
            detail = log.read_text(errors="replace") if log.exists() else ""
            errors = [line for line in detail.splitlines()
                      if line.startswith("error:")]
            first = errors[0] if errors else ""
            signature = FUNCTION.search(first)
            function = signature.group(1) if signature else ""
            parameters = signature.group(2).strip() if signature else ""
            arity = parameters.count(",") + 1 if parameters else 0
            if "stack arguments are not supported" in first:
                kind = "stack_arguments"
            elif "too many arguments" in first:
                kind = "too_many_arguments"
            elif "A call to built-in function" in first:
                kind = "unsupported_builtin"
            elif "unsupported signed division" in first:
                kind = "unsupported_signed_division"
            else:
                kind = "unmatched_first_error"
            results.append((unit, row["id"], row["function"], kind,
                            function, arity,
                            "yes" if "stack arguments are not supported" in detail
                            else "no", str(log), first))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("link_unit", "id", "selected_function", "first_error",
                         "reported_function", "reported_arity",
                         "has_stack_argument_error", "codegen_log", "first_error_line"))
        writer.writerows(results)


if __name__ == "__main__":
    main()
