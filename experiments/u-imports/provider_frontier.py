#!/usr/bin/env python3
"""Find rejected cut roots with admissible provider substitutions."""
import argparse
import csv
from pathlib import Path
import re


DENIED = re.compile(r"calling kernel function (\S+) is not allowed")


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coverage", type=Path, required=True)
    parser.add_argument("--load", type=Path, required=True)
    parser.add_argument("--source-audit", type=Path, required=True,
                        help="admitted object audit; only retained source bodies are exports")
    parser.add_argument("--decisions", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--targets-out", type=Path,
                        help="write admitted callees to bind per retry root")
    parser.add_argument("--previous-targets", type=Path, action="append", default=[],
                        help="retain source-bearing provider bindings from earlier retries")
    parser.add_argument("--binding-table", type=Path,
                        help="raw cut bindings for newly admitted provider edges")
    parser.add_argument("--prior-load", type=Path,
                        help="previous guest admissions; requires --binding-table")
    args = parser.parse_args()
    if bool(args.binding_table) != bool(args.prior_load):
        parser.error("--binding-table and --prior-load must be supplied together")
    compiled = {row["id"]: row for row in read(args.coverage)}
    source_bodies = {row["id"] for row in read(args.source_audit)
                     if row["status"] == "source_body"}
    admitted = {row["id"] for row in read(args.load)
                if row["verified"] == "pass"}
    if source_bodies - admitted:
        parser.error("source audit contains a source body without guest admission")
    admitted &= source_bodies
    exports = {}
    for ident in admitted:
        row = compiled[ident]
        if row["bpf_codegen"] == "pass":
            exports.setdefault(row["function"], []).append(ident)
    frontier = {}
    for row in read(args.decisions):
        if row["cluster"] != "native_kfunc_permission":
            continue
        match = DENIED.search(row["terminal_message"])
        if match and len(exports.get(match.group(1), ())) == 1:
            frontier.setdefault(row["id"], set()).add(match.group(1))
    for table in args.previous_targets:
        for row in read(table):
            if (row["id"] in compiled and row["id"] not in admitted and
                    len(exports.get(row["callee"], ())) == 1):
                frontier.setdefault(row["id"], set()).add(row["callee"])
    if args.binding_table:
        prior = {row["id"] for row in read(args.prior_load)
                 if row["verified"] == "pass"}
        newly_admitted = {compiled[ident]["function"] for ident in admitted - prior}
        for row in read(args.binding_table):
            ident, callee = row["id"], row["callee"]
            if (ident in compiled and ident not in admitted and
                    row["binding"] in ("native_candidate", "compiled_missing_btf") and
                    callee in newly_admitted and len(exports.get(callee, ())) == 1):
                frontier.setdefault(ident, set()).add(callee)
    args.out.write_text("".join(name + "\n" for name in sorted(
        {compiled[ident]["function"] for ident in frontier})))
    if args.targets_out:
        args.targets_out.write_text("id\tcallee\n" + "".join(
            f"{ident}\t{callee}\n"
            for ident in sorted(frontier, key=int)
            for callee in sorted(frontier[ident])))
    print(f"admitted_exports={len(exports)} retry_roots={len(frontier)}")


if __name__ == "__main__":
    main()
