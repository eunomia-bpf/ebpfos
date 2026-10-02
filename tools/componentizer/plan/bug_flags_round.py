#!/usr/bin/env python3
"""Inventory BUG/WARN callsite flags in saved component LLVM IR."""
import argparse
import collections
import concurrent.futures
import csv
import gzip
import os
from pathlib import Path
import subprocess


BUGFLAG_WARNING = 1  # kernel/include/asm-generic/bug.h


def scan(row, components, plugin, out):
    name = row["component"]
    source = components / name.replace(":", "_") / "pre-abi.ll.gz"
    if not source.exists():
        return name, None
    record = out / "candidates" / (name.replace(":", "_") + ".tsv")
    record.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(source, "rb") as ir:
        result = subprocess.run(
            ["opt", "-load-pass-plugin=" + str(plugin),
             "-passes=p-x86-bug-flags,verify", "-disable-output", "-"],
            input=ir.read(), capture_output=True,
            env={**os.environ, "P_X86_BUG_RECORD": str(record)})
    if result.returncode:
        raise RuntimeError(f"{name}: {result.stderr.decode(errors='replace')}")
    with record.open(newline="") as stream:
        return name, list(csv.DictReader(stream, delimiter="\t"))


def classify(site):
    if site["flags"] == "dynamic":
        return "dynamic_flags"
    warning = int(site["flags"]) & BUGFLAG_WARNING
    if site["asm_kind"] == "trap":
        return "recoverable_warning" if warning else "terminal_bug"
    if site["asm_kind"] == "record":
        return "warning_record" if warning else "other_bug_record"
    return "other_bug_asm"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coverage", type=Path, required=True)
    parser.add_argument("--components", type=Path, required=True)
    parser.add_argument("--plugin", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with args.coverage.open(newline="") as stream:
        candidates = list(csv.DictReader(stream, delimiter="\t"))
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        scanned = list(pool.map(lambda row: scan(row, args.components.resolve(),
                                                   args.plugin.resolve(), args.out.resolve()),
                                candidates))
    stops = {row["component"]: row["stop_reason"] for row in candidates}
    sites = []
    for name, records in scanned:
        for record in records or []:
            sites.append({"component": name, **record, "class": classify(record),
                          "first_stop": stops[name]})
    fields = ("component", "function", "line", "asm_kind", "flags", "class",
              "first_stop")
    with (args.out / "sites.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(sites)
    totals = collections.Counter(site["class"] for site in sites)
    with (args.out / "classes.tsv").open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("class", "asm_calls", "affected_candidates"))
        for kind, count in totals.most_common():
            writer.writerow((kind, count,
                             len({site["component"] for site in sites if site["class"] == kind})))
    with (args.out / "first-stops.tsv").open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("class", "first_stop", "affected_candidates"))
        for kind, stop in sorted({(site["class"], site["first_stop"]) for site in sites}):
            writer.writerow((kind, stop, len({site["component"] for site in sites
                                           if site["class"] == kind and site["first_stop"] == stop})))
    print(f"candidates={len(candidates)} scanned={sum(records is not None for _, records in scanned)} "
          f"bug_sites={len(sites)}")


if __name__ == "__main__":
    main()
