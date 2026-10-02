#!/usr/bin/env python3
"""Classify libbpf's missing extern BTF symbols against the matching LTO IR."""

import argparse
import csv
from pathlib import Path
import re
import subprocess

from run import guest_results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coverage", type=Path, required=True)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--ir", type=Path, required=True)
    parser.add_argument("--guest-log", type=Path, action="append", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    functions = {row["function"] for row in csv.DictReader(
        args.inventory.open(), delimiter="\t")}
    defined = {}
    nm = subprocess.check_output(["llvm-nm", "--defined-only", str(args.ir)],
                                 text=True)
    for line in nm.splitlines():
        parts = line.split()
        if len(parts) == 3:
            defined[parts[2]] = parts[1]
    cases = {}
    for path in args.guest_log:
        cases.update(guest_results(path.read_text(errors="replace")))

    rows = []
    for row in csv.DictReader(args.coverage.open(), delimiter="\t"):
        if row["first_failure"] != "unresolved_external_btf":
            continue
        detail = cases.get(row["id"], "")
        match = re.search(r"failed to find BTF for extern '([^']+)'", detail)
        symbol = match.group(1) if match else ""
        if symbol in functions:
            kind = "same_ir_function"
        elif defined.get(symbol, "").lower() in {"t", "w"}:
            kind = "text_without_ir_body"
        elif symbol in defined:
            kind = "defined_nonfunction"
        elif symbol:
            kind = "external_to_ir"
        else:
            kind = "symbol_not_in_guest_log"
        rows.append((row["id"], row["function"], symbol, kind))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w") as output:
        writer = csv.writer(output, delimiter="\t", lineterminator="\n")
        writer.writerow(("id", "function", "missing_symbol", "ir_class"))
        writer.writerows(rows)


if __name__ == "__main__":
    main()
