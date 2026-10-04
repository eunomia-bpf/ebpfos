#!/usr/bin/env python3
"""Audit a full-set selection of previously KVM-tested canonical objects."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re

from canonical import digest, selection


def table(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def source_run(obj):
    for parent in Path(obj).resolve().parents:
        if (parent / "inputs.json").exists():
            return parent
    raise SystemExit(f"object has no run manifest: {obj}")


def audited_denials(run, manifest):
    inputs = json.loads((run / "inputs.json").read_text())
    if not inputs.get("cut_native_callees") or \
            digest(Path(inputs["image"])) != manifest["image_sha256"] or \
            digest(Path(inputs["ir"])) != manifest["ir_sha256"]:
        raise SystemExit(f"noncanonical cut source: {run}")
    denied = set()
    tested = set()
    guests = sorted(run.glob("guests/*/guest.log"))
    if not guests:
        raise SystemExit(f"source has no guest batches: {run}")
    for log in guests:
        if (log.parent / "qemu-exit-code.txt").read_text().strip() != "0" or \
                (log.parent / "kernel-image.sha256").read_text().split()[0] != \
                manifest["image_sha256"]:
            raise SystemExit(f"incomplete or wrong-image guest batch: {log}")
        current = None
        begins = ends = 0
        data = log.read_text(errors="replace")
        for line in data.splitlines():
            begin = re.search(r"F_CASE_BEGIN (\d+)__unit__closure", line)
            if begin:
                current = begin.group(1)
                tested.add(current)
                begins += 1
            if "calling kernel function " in line and " is not allowed" in line:
                if current is None:
                    raise SystemExit(f"denial outside a load case: {log}")
                denied.add(current)
            if "F_CASE_END " in line:
                current = None
                ends += 1
        if begins != ends or "F_GUEST_END" not in data:
            raise SystemExit(f"incomplete guest case markers: {log}")
    return denied, tested, len(guests)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("selection", type=Path)
    parser.add_argument("--x86-residue", type=Path)
    args = parser.parse_args()
    manifest, names = selection()
    coverage = table(args.selection / "coverage.tsv")
    bindings = table(args.selection / "bindings.tsv")
    for label, rows in (("coverage", coverage), ("bindings", bindings)):
        if len(rows) != len(names) or {row["function"] for row in rows} != set(names):
            raise SystemExit(f"{label} is not the canonical function set")
    by_id = {row["id"]: row for row in coverage}
    if len(by_id) != len(coverage):
        raise SystemExit("duplicate coverage IDs")
    for row in bindings:
        covered = by_id.get(row["id"])
        if covered is None or row["function"] != covered["function"] or \
                row["bpf_codegen"] != covered["bpf_codegen"] or \
                row["verified"] != covered["verified"]:
            raise SystemExit(f"binding mismatch for {row['id']}")
        if row["bpf_codegen"] == "pass" and not Path(row["object"]).is_file():
            raise SystemExit(f"missing compiled object: {row['object']}")
    sources = {source_run(row["object"]) for row in bindings if row["object"]}
    denials = {source: audited_denials(source, manifest) for source in sources}
    for row in bindings:
        if row["object"] and row["id"] not in \
                denials[source_run(row["object"])][1]:
            raise SystemExit(f"selected object lacks its guest case: {row['id']}")
    chosen = sum(row["id"] in denials[source_run(row["object"])][0]
                 for row in bindings if row["object"])
    failures = Counter(row["first_failure"] for row in coverage
                       if row["first_failure"])
    if args.x86_residue:
        split = table(args.x86_residue)
        if sum(int(row["functions"]) for row in split) != \
                failures["unmapped_x86_operation"]:
            raise SystemExit("x86 opcode/section split does not match")
    compiled = sum(row["bpf_codegen"] == "pass" for row in coverage)
    admitted = sum(row["verified"] == "pass" for row in coverage)
    if any(row["bpf_codegen"] == "pass" and row["verified"] == "not_run"
           for row in coverage):
        raise SystemExit("compiled object lacks a guest verdict")
    print(f"functions={len(names)} compiled={compiled} admitted={admitted} "
          f"selected_import_denials={chosen} "
          f"source_guest_batches={sum(count for _, _, count in denials.values())} "
          f"compiled_native_sites={sum(int(row['native_call_sites']) for row in bindings if row['bpf_codegen'] == 'pass')} "
          f"admitted_native_sites={sum(int(row['native_call_sites']) for row in bindings if row['verified'] == 'pass')}")
    print("first_failures=" + ", ".join(f"{key}:{value}" for key, value in
                                      failures.most_common()))


if __name__ == "__main__":
    main()
