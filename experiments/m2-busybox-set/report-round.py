#!/usr/bin/env python3
"""Publish the BusyBox joined set and ranked KVM rerun from complete raw rows."""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path


LANE = Path(__file__).resolve().parent


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", required=True, type=Path)
    args = parser.parse_args()
    raw = args.raw.resolve()
    source = rows(LANE.parents[1] /
                  "results/m2-busybox-frontier-20261001/executed-frontier.tsv")
    selected = rows(raw / "selection.tsv")
    measured = rows(raw / "current/coverage.tsv")
    by_name = {row["function"]: row for row in measured}
    if len(by_name) != len(measured) or set(by_name) != {
            row["function"] for row in selected}:
        raise RuntimeError("KVM census does not cover the selected execution set")
    pending = [row["function"] for row in measured if
               row["verified"] == "not_run" and row["bpf_codegen"] == "pass"]
    incomplete = [row["function"] for row in measured if row["first_failure"] in
                  ("driver_exception", "guest_run_failed", "guest_case_missing")]
    if pending or incomplete:
        raise RuntimeError(f"incomplete coverage: {len(pending)} pending, "
                           f"{len(incomplete)} interrupted")
    inputs = json.loads((raw / "current/inputs.json").read_text())
    image = Path(inputs["image"])
    image_hash = hashlib.sha256(image.read_bytes()).hexdigest()
    gitlink_path = next((parent / "gitlink.txt" for parent in image.parents
                         if (parent / "gitlink.txt").exists()), None)
    gitlink = gitlink_path.read_text().strip() if gitlink_path else "unrecorded"
    guests = sorted((raw / "current/guests").glob("*/guest.log"))
    if not guests:
        raise RuntimeError("no real KVM guest logs")
    for guest in guests:
        log = guest.read_text(errors="replace")
        if "F_GUEST_END" not in log or "smp: Brought up 1 node, 4 CPUs" not in log:
            raise RuntimeError(f"incomplete four-vCPU KVM batch: {guest}")
        if (guest.parent / "kernel-image.sha256").read_text().split()[0] != image_hash:
            raise RuntimeError(f"wrong guest image: {guest}")

    groups = defaultdict(Counter)
    failures = Counter()
    for old in selected:
        new = by_name[old["function"]]
        group = groups[old["subsystem"]]
        group["matched"] += 1
        group["bpf"] += new["bpf_codegen"] == "pass"
        group["verified"] += new["verified"] == "pass"
        if new["first_failure"]:
            failures[new["first_failure"]] += 1
    total = sum(groups.values(), Counter())
    table = ["| Subsystem | Joined to current IR | BPF compiled | Guest verified |",
             "| --- | ---: | ---: | ---: |"]
    for name in sorted(groups):
        group = groups[name]
        table.append(f"| {name} | {group['matched']:,} | {group['bpf']:,} | "
                     f"{group['verified']:,} |")
    table.append(f"| **Total** | **{total['matched']:,}** | **{total['bpf']:,}** | "
                 f"**{total['verified']:,}** |")
    shared = [
        f"Pinned kernel gitlink: `{gitlink}`; compiler-pass revision: "
        f"`{inputs['revision']}`; Clang/LLVM: "
        f"`{inputs['clang']}` / `{inputs['llc']}`. Guest image SHA-256: "
        f"`{image_hash}`. {len(guests)} real four-vCPU KVM batches completed.",
        "The 1,077 names come from the earlier BusyBox function trace; that "
        "trace image differs from this LTO/verifier image. Exact-name joins "
        "are comparative. A synthetic-entry verifier pass is load admission, "
        "not live execution. Arena compat isolation is not verification.",
    ]
    joined = ["# BusyBox executed-function set", "",
              "The original four-vCPU KVM BusyBox trace observed 1,239 "
              "ftrace-visible function addresses; 1,077 joined exactly to "
              "the original LTO IR. The preserved 1,077-name frontier table "
              "is the fixed selection for this round. "
              f"**{len(selected):,}** names join uniquely to the current IR; "
              f"**{len(source) - len(selected):,}** do not.", "",
              *shared, "", *table, "",
              f"Raw current compiler and verifier rows: `{args.raw}`. "
              "The original trace summary is retained in git history; its "
              "raw `/tmp` trace was lost in the workspace restart.", ""]
    (LANE / "joined.md").write_text("\n".join(joined))

    forms = rows(raw / "frontier/forms.tsv")
    solo = sorted((row for row in forms if int(row["sole_form_executed"])),
                  key=lambda row: (-int(row["sole_form_executed"]),
                                   -int(row["affected_executed"])))
    blocked = sum(row["first_failure"] == "unmapped_x86_operation"
                  for row in measured)
    current = ["# Current BusyBox execution-set rerun", "",
               f"**{len(selected):,} selected; {total['bpf']:,} BPF compiled; "
               f"{total['verified']:,} stock-verifier admissions.** "
               f"{blocked:,} functions have an unmapped x86 form in their "
               "same-IR direct-call closure.", "", *shared, "",
               "The generic pass stack uses the exact-image KOperation BTF "
               "IDs, typed bound imports, BTF line normalization and "
               "defined-function ABI packing. The KOperation table is "
               f"`{hashlib.sha256((raw / 'frontier/generator/lowering-table.tsv').read_bytes()).hexdigest()}` "
               "(SHA-256).", "", *table, "",
               "## First failure", "", "| Pattern | Functions |",
               "| --- | ---: |"]
    for pattern, count in failures.most_common():
        current.append(f"| `{pattern}` | {count:,} |")
    current += ["", "## Ranked single-form preflight blockers", "",
                "| Exact form | Sole-form functions | Affected functions | Class |",
                "| --- | ---: | ---: | --- |"]
    for row in solo[:12]:
        current.append(f"| `{row['form_sha256']}` | "
                       f"{int(row['sole_form_executed']):,} | "
                       f"{int(row['affected_executed']):,} | "
                       f"`{row['semantic_class']}:{row['status']}` |")
    current += ["", "Sole-form counts identify closures whose x86 preflight "
                "would clear if that one exact form were mapped; they do not "
                "predict verifier admission. Direct calls outside this IR and "
                "indirect calls are excluded. " + shared[1], "",
                f"Raw coverage, per-form ranking and guest logs: `{args.raw}`.", ""]
    (LANE / "current.md").write_text("\n".join(current))
    print(f"selected={len(selected)} bpf={total['bpf']} "
          f"verified={total['verified']} blocked={blocked}")


if __name__ == "__main__":
    main()
