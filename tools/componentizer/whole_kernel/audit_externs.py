#!/usr/bin/env python3
"""Classify libbpf's missing extern BTF symbols against the matching LTO IR."""

import argparse
import csv
from pathlib import Path
import re
import subprocess



CASE = re.compile(r"F_CASE_BEGIN (\d+)__unit__closure")
OBJECT = re.compile(r"^OBJECT /objects/(\d+)__unit__closure\.o")
MISSING = re.compile(r"failed to find BTF for extern '([^']+)'")


def missing_symbols(paths, wanted):
    """Retain the first missing extern for each selected guest case."""
    found = {}
    for path in paths:
        current = None
        for line in path.open(errors="replace"):
            begin = CASE.search(line) or OBJECT.search(line)
            if begin:
                current = begin.group(1)
            if current in wanted and current not in found:
                match = MISSING.search(line)
                if match:
                    found[current] = match.group(1)
            if "F_CASE_END " in line:
                current = None
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coverage", type=Path, required=True)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--ir", type=Path, required=True)
    parser.add_argument("--guest-log", type=Path, action="append", default=[])
    parser.add_argument("--guest-dir", type=Path,
                        help="directory containing numbered guest batches")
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
    rows = [row for row in csv.DictReader(args.coverage.open(), delimiter="\t")
            if row["first_failure"] == "unresolved_external_btf"]
    paths = list(args.guest_log)
    if args.guest_dir:
        paths.extend(sorted(args.guest_dir.glob("*/guest.log")))
    if not paths:
        parser.error("provide --guest-log or --guest-dir")
    symbols = missing_symbols(paths, {row["id"] for row in rows})

    classified = []
    for row in rows:
        symbol = symbols.get(row["id"], "")
        if symbol in functions:
            kind = "same_ir_function"
        elif defined.get(symbol, "").lower() in {"t", "w"}:
            kind = "text_without_ir_body"
        elif symbol in defined:
            kind = "defined_nonfunction"
        elif symbol.startswith("bpf_ebpfos_effect_"):
            kind = "generated_effect_unavailable"
        elif symbol:
            kind = "external_to_ir"
        else:
            kind = "symbol_not_in_guest_log"
        classified.append((row["id"], row["function"], symbol, kind))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w") as output:
        writer = csv.writer(output, delimiter="\t", lineterminator="\n")
        writer.writerow(("id", "function", "missing_symbol", "ir_class"))
        writer.writerows(classified)


if __name__ == "__main__":
    main()
