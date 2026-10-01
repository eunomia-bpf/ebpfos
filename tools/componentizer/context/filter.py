#!/usr/bin/env python3
"""Reject unresolved imports not admitted for a non-sleepable callback context."""
import argparse
import csv
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("object", type=Path, help="LLVM bitcode or BPF ELF")
    parser.add_argument("--context", choices=("timer", "softirq", "irq"), required=True)
    parser.add_argument("--capabilities", type=Path, required=True,
                        help="TSV of registered kfunc names and allowed contexts")
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    with args.capabilities.open() as file:
        reader = csv.DictReader(file, delimiter="\t")
        if reader.fieldnames != ["import", "contexts", "may_sleep"]:
            parser.error("capabilities must have import, contexts, may_sleep columns")
        rows = list(reader)
    if any(row["may_sleep"] not in ("0", "1") or not row["import"]
           for row in rows):
        parser.error("capabilities contain an invalid import or may_sleep value")
    allowed = {row["import"] for row in rows if row["may_sleep"] == "0" and
               args.context in row["contexts"].split(",")}
    symbols = subprocess.check_output(["llvm-nm", "-u", str(args.object)], text=True)
    imports = sorted({line.split()[-1] for line in symbols.splitlines() if line.split()
                      and not line.split()[-1].startswith("llvm.")})
    rejected = sorted(set(imports) - allowed)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    with args.report.open("w") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(("import", "context", "status"))
        writer.writerows((name, args.context,
                          "rejected" if name in rejected else "allowed")
                         for name in imports)
    print(f"context={args.context} imports={len(imports)} rejected={len(rejected)}")
    return bool(rejected)


if __name__ == "__main__":
    raise SystemExit(main())
