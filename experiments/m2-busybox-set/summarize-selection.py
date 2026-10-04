#!/usr/bin/env python3
"""Audit or reconcile a full-set selection of KVM-tested canonical objects."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
from typing import NamedTuple

from canonical import digest, selection


class GuestCases(NamedTuple):
    denied: set[str]
    tested: set[str]
    successful: set[str]
    batches: int


def table(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def source_run(obj):
    for parent in Path(obj).resolve().parents:
        if (parent / "inputs.json").exists():
            return parent
    raise SystemExit(f"object has no run manifest: {obj}")


def audited_cases(run, manifest):
    inputs = json.loads((run / "inputs.json").read_text())
    if not inputs.get("cut_native_callees") or \
            digest(Path(inputs["image"])) != manifest["image_sha256"] or \
            digest(Path(inputs["ir"])) != manifest["ir_sha256"]:
        raise SystemExit(f"noncanonical cut source: {run}")
    denied = set()
    tested = set()
    successful = set()
    guests = sorted(run.glob("guests/*/guest.log"))
    if not guests:
        raise SystemExit(f"source has no guest batches: {run}")
    for log in guests:
        if (log.parent / "qemu-exit-code.txt").read_text().strip() != "0" or \
                (log.parent / "kernel-image.sha256").read_text().split()[0] != \
                manifest["image_sha256"]:
            raise SystemExit(f"incomplete or wrong-image guest batch: {log}")
        current = None
        load_zero = case_zero = False
        begins = ends = 0
        data = log.read_text(errors="replace")
        for line in data.splitlines():
            begin = re.search(r"F_CASE_BEGIN (\d+)__unit__closure", line)
            if begin:
                if current is not None:
                    raise SystemExit(f"nested guest case: {log}")
                current = begin.group(1)
                load_zero = case_zero = False
                tested.add(current)
                begins += 1
            if "calling kernel function " in line and " is not allowed" in line:
                if current is None:
                    raise SystemExit(f"denial outside a load case: {log}")
                denied.add(current)
            if current and line.strip() == "LOAD_RESULT 0":
                load_zero = True
            case_rc = re.search(r"F_CASE_RC (\d+)__unit__closure 0\s*$", line)
            if case_rc and case_rc.group(1) == current:
                case_zero = True
            end = re.search(r"F_CASE_END (\d+)__unit__closure", line)
            if end:
                if end.group(1) != current:
                    raise SystemExit(f"mismatched guest case markers: {log}")
                if load_zero and case_zero:
                    successful.add(current)
                current = None
                ends += 1
        if current is not None or begins != ends or "F_GUEST_END" not in data:
            raise SystemExit(f"incomplete guest case markers: {log}")
    return GuestCases(denied, tested, successful, len(guests))


def reconcile(coverage, bindings, runs, output, manifest):
    by_id = {row["id"]: row for row in coverage}
    bound = {row["id"]: row for row in bindings}
    changes = []
    for run in runs:
        run = run.resolve()
        cases = audited_cases(run, manifest)
        for row in table(run / "coverage.tsv"):
            ident = row["id"]
            if ident not in by_id or row["function"] != by_id[ident]["function"]:
                raise SystemExit(f"candidate is outside the canonical set: {run} {ident}")
            if ident not in cases.successful or by_id[ident]["verified"] == "pass":
                continue
            obj = run / "objects" / f"{ident}.o"
            if row["bpf_codegen"] != "pass" or ident not in cases.tested or \
                    not obj.is_file():
                raise SystemExit(f"guest-admitted candidate lacks BPF object: {obj}")
            updated = row.copy()
            updated.update(guest_load="pass", verified="pass", first_failure="")
            by_id[ident] = updated
            bound[ident] = {**bound[ident], "variant": "guest_admitted",
                            "bpf_codegen": "pass", "verified": "pass",
                            "native_call_sites": row["native_calls"],
                            "compiled_exports": row["compiled_exports"],
                            "object": str(obj)}
            changes.append(f"{row['function']}:{run.name}")
    output.mkdir(parents=True, exist_ok=False)
    for filename, source, updated in (("coverage.tsv", coverage, by_id),
                                      ("bindings.tsv", bindings, bound)):
        with (output / filename).open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=source[0].keys(),
                                    delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(updated[row["id"]] for row in source)
    print("reconciled=" + ",".join(changes))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("selection", type=Path)
    parser.add_argument("--x86-residue", type=Path)
    parser.add_argument("--reconcile-from", type=Path, action="append", default=[])
    parser.add_argument("--output", type=Path)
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
    if args.reconcile_from:
        if not args.output:
            raise SystemExit("--output is required with --reconcile-from")
        reconcile(coverage, bindings, args.reconcile_from, args.output, manifest)
        coverage = table(args.output / "coverage.tsv")
        bindings = table(args.output / "bindings.tsv")
    sources = {source_run(row["object"]) for row in bindings if row["object"]}
    cases = {source: audited_cases(source, manifest) for source in sources}
    for row in bindings:
        if row["object"] and row["id"] not in \
                cases[source_run(row["object"])].tested:
            raise SystemExit(f"selected object lacks its guest case: {row['id']}")
        if row["object"] and (row["id"] in
                cases[source_run(row["object"])].successful) != \
                (row["verified"] == "pass"):
            raise SystemExit(f"selected guest verdict differs from table: {row['id']}")
    chosen = sum(row["id"] in cases[source_run(row["object"])].denied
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
          f"source_guest_batches={sum(source.batches for source in cases.values())} "
          f"compiled_native_sites={sum(int(row['native_call_sites']) for row in bindings if row['bpf_codegen'] == 'pass')} "
          f"admitted_native_sites={sum(int(row['native_call_sites']) for row in bindings if row['verified'] == 'pass')}")
    print("first_failures=" + ", ".join(f"{key}:{value}" for key, value in
                                      failures.most_common()))


if __name__ == "__main__":
    main()
