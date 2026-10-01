#!/usr/bin/env python3
"""Summarize a complete linked-kernel and module KVM census."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path


def read_rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--modules", type=Path, required=True)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run = args.run.resolve()
    metadata = dict(line.strip().split("=", 1) for line in args.inputs.read_text().splitlines()
                    if "=" in line)
    units = [("vmlinux", run / "vmlinux")]
    for row in read_rows(args.modules):
        name = Path(row["optimized_ir"]).parent.name
        units.append((row["module"], run / name))
    records = []
    all_rows = []
    revision = None
    for name, folder in units:
        inventory = read_rows(folder / "inventory/functions.tsv")
        rows = read_rows(folder / "coverage.tsv")
        ids = {row["id"] for row in rows}
        if len(rows) != len(inventory) or len(ids) != len(rows):
            raise RuntimeError(f"incomplete function coverage: {name} "
                               f"{len(rows)}/{len(inventory)}")
        pending = [row for row in rows if row["bpf_codegen"] == "pass"
                   and row["verified"] == "not_run"]
        if pending:
            raise RuntimeError(f"guest load pending for {len(pending)} {name} functions")
        interrupted = [row for row in rows if row["first_failure"] in
                       ("guest_run_failed", "guest_case_missing")]
        if interrupted:
            raise RuntimeError(f"retry {len(interrupted)} interrupted guest cases in {name}")
        for batch in (folder / "guests").glob("*/kernel-image.sha256"):
            if batch.read_text().split()[0] != metadata["image_sha256"]:
                raise RuntimeError(f"guest image mismatch in {batch}")
        used = json.loads((folder / "inputs.json").read_text())["revision"]
        if revision and used != revision:
            raise RuntimeError(f"pass revision mismatch in {name}")
        revision = used
        bpf = sum(row["bpf_codegen"] == "pass" for row in rows)
        verified = sum(row["verified"] == "pass" for row in rows)
        records.append((name, len(rows), bpf, verified))
        all_rows.extend(rows)

    patterns = Counter(row["first_failure"] for row in all_rows
                       if row["first_failure"])
    operations = Counter()
    for row in all_rows:
        operations.update(set(filter(None,
                                     row["koperation_classes"].split(","))))
    total = sum(record[1] for record in records)
    bpf = sum(record[2] for record in records)
    verified = sum(record[3] for record in records)
    internal = sum(int(row["internal_calls"]) for row in all_rows)
    donor = sum(int(row["donor_calls"]) for row in all_rows)
    indirect = sum(int(row["indirect_calls"]) for row in all_rows)

    lines = [
        "# Whole-kernel LTO function baseline",
        "",
        f"Pinned kernel gitlink: `{metadata['gitlink']}`. Upstream "
        "`CONFIG_LTO_CLANG_FULL=y`; Clang/LLVM 18.1.3; stock verifier in a "
        "real four-vCPU KVM guest. Each load uses the boot image built from "
        "the same source/config as the linked LLVM IR and module link units.",
        "",
        f"Guest image SHA-256: `{metadata['image_sha256']}`. "
        f"Config SHA-256: `{metadata['config_sha256']}`. "
        f"Linked IR SHA-256: `{metadata['vmlinux_ir_sha256']}`. "
        f"F/P/U/arena pass revision: `{revision}`.",
        "The generic guest runner's `kernel-head.txt` samples the concurrently "
        "changing shared checkout; each batch's `kernel-image.sha256` instead "
        "identifies the actual boot image and is checked against the build input.",
        "",
        f"**Global baseline: {total:,} defined functions; {bpf:,} compiled "
        f"to BPF; {verified:,} accepted by the guest verifier.**",
        "",
        "| Link unit | Defined | BPF compiled | Guest verified |",
        "| --- | ---: | ---: | ---: |",
    ]
    for name, count, compiled, passed in records:
        lines.append(f"| `{name}` | {count:,} | {compiled:,} | {passed:,} |")
    lines.extend([
        f"| **Total** | **{total:,}** | **{bpf:,}** | **{verified:,}** |",
        "",
        f"Direct call sites resolved within link units: {internal:,}. "
        f"Direct donor call sites: {donor:,}. Indirect call sites: {indirect:,}. "
        "These count call sites, including repeats, rather than distinct symbols.",
        "",
        "## First failure patterns",
        "",
        "Each function has one first failure. An unmapped P x86 operation "
        "in a direct-call closure is counted before BPF emission; it was "
        "not submitted to the verifier.",
        "",
        "| Pattern | Functions |",
        "| --- | ---: |",
    ])
    for name, count in patterns.most_common(15):
        lines.append(f"| `{name}` | {count:,} |")
    lines.extend(["", "## KOperation classes in failed closures", "",
                  "These classes overlap; one function may have several.", "",
                  "| Class | Functions |", "| --- | ---: |"])
    for name, count in operations.most_common(12):
        lines.append(f"| `{name}` | {count:,} |")
    lines.extend([
        "",
        "Raw compiler logs, per-function rows/objects and KVM guest logs: "
        "`results/m2-whole-kernel-20261001/`. Arena-based compat "
        "components provide isolation, not verification. A verifier pass "
        "here is load admission for the synthetic entry, not a live "
        "component takeover or execution proof.",
        "",
    ])
    args.out.write_text("\n".join(lines))
    print(f"total={total} bpf={bpf} verified={verified}")


if __name__ == "__main__":
    main()
