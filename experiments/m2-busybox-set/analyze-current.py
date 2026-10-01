#!/usr/bin/env python3
"""Join a selected current whole-kernel rerun to the BusyBox execution set."""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from pathlib import Path
import json

from analyze import CATEGORIES


def read_rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executed", type=Path, required=True)
    parser.add_argument("--rerun", type=Path, required=True)
    parser.add_argument("--table", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    traced = [row for row in read_rows(args.executed) if row["join"] == "exact"]
    current = read_rows(args.rerun / "coverage.tsv")
    by_name = {row["function"]: row for row in current}
    if len(by_name) != len(current) or set(by_name) != {row["function"] for row in traced}:
        raise RuntimeError("rerun does not cover the exact-joined execution set")
    unfinished = [row["function"] for row in current if row["first_failure"] in
                  ("driver_exception", "guest_run_failed", "guest_case_missing")]
    if unfinished:
        raise RuntimeError(f"incomplete rerun rows: {unfinished[:10]}")
    guest_paths = sorted((args.rerun / "guests").glob("*/guest.log"))
    if not guest_paths:
        raise RuntimeError("no guest load evidence")
    hashes = set()
    for path in guest_paths:
        text = path.read_text(errors="replace")
        if "F_GUEST_END" not in text or "smp: Brought up 1 node, 4 CPUs" not in text:
            raise RuntimeError(f"incomplete four-vCPU KVM guest: {path}")
        hashes.add((path.parent / "kernel-image.sha256").read_text().split()[0])
    if len(hashes) != 1:
        raise RuntimeError("guest batches used different kernel images")

    groups = defaultdict(Counter)
    failures = Counter()
    gained = []
    lost = []
    for old in traced:
        new = by_name[old["function"]]
        group = groups[old["subsystem"]]
        group["functions"] += 1
        for prefix, row in (("baseline", old), ("rerun", new)):
            group[prefix + "_compiled"] += row["bpf_codegen"] == "pass"
            group[prefix + "_verified"] += row["verified"] == "pass"
        if new["first_failure"]:
            failures[new["first_failure"]] += 1
        if old["verified"] != "pass" and new["verified"] == "pass":
            gained.append(old["function"])
        if old["verified"] == "pass" and new["verified"] != "pass":
            lost.append((old["function"], new["first_failure"]))

    inputs = json.loads((args.rerun / "inputs.json").read_text())
    table_hash = hashlib.sha256(args.table.read_bytes()).hexdigest()
    lines = ["# BusyBox executed-function compiler rerun", "",
             f"Same saved LTO IR and guest image as the global baseline. "
             f"Compiler-pass revision: `{inputs['revision']}`; Clang/LLVM: "
             f"`{inputs['clang']}` / `{inputs['llc']}`. "
             "Generated KOperation table SHA-256: "
             f"`{table_hash}`. Image SHA-256: `{next(iter(hashes))}`. "
             f"**{len(guest_paths)} real four-vCPU KVM guest batches** completed.", "",
             "| Subsystem | Exact joins | Baseline BPF | Rerun BPF | Baseline verified | Rerun verified |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for name in CATEGORIES:
        group = groups[name]
        lines.append(f"| {name} | {group['functions']} | "
                     f"{group['baseline_compiled']} | {group['rerun_compiled']} | "
                     f"{group['baseline_verified']} | {group['rerun_verified']} |")
    total = Counter()
    for group in groups.values():
        total.update(group)
    lines += [f"| **Total** | **{total['functions']:,}** | "
              f"**{total['baseline_compiled']:,}** | "
              f"**{total['rerun_compiled']:,}** | "
              f"**{total['baseline_verified']:,}** | "
              f"**{total['rerun_verified']:,}** |", "",
              "## Rerun first failures", "",
              "| Pattern | Functions |", "| --- | ---: |"]
    for pattern, count in failures.most_common():
        lines.append(f"| `{pattern}` | {count:,} |")
    lines += ["", f"New verifier passes: {len(gained)}; lost verifier passes: "
              f"{len(lost)}."]
    if gained:
        lines += ["", "New passes: " + ", ".join(f"`{name}`" for name in sorted(gained)) + "."]
    if lost:
        lines += ["", "Lost passes: " + ", ".join(
            f"`{name}` (`{reason}`)" for name, reason in sorted(lost)) + "."]
    lines += ["", "The rerun uses the stricter descriptor-backed KOperation "
              "table and newer committed F/P/U/arena passes, so it is a "
              "pipeline comparison, not a single-change attribution. "
              "Synthetic entry verifier admission does not show the traced "
              "function executing as a live component. The traced BusyBox "
              "kernel has another configuration and revision; exact-name "
              "joins are comparative. Arena compat isolation is not "
              "verification.", "",
              f"Raw selected rows, compiler logs and guest logs: `{args.rerun}`.", ""]
    args.report.write_text("\n".join(lines))
    print(f"exact={total['functions']} bpf={total['rerun_compiled']} "
          f"verified={total['rerun_verified']} guests={len(guest_paths)}")


if __name__ == "__main__":
    main()
