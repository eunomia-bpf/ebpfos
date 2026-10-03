#!/usr/bin/env python3
"""Rank exact x86 forms blocking the traced BusyBox functions in LTO IR."""

import argparse
import base64
from collections import Counter, defaultdict
import csv
import hashlib
from pathlib import Path
import runpy
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/componentizer/plan"))
from x86_ir_round import family, lowering  # noqa: E402


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def key(row):
    return tuple(row[name] for name in ("kind", "asm_or_intrinsic_b64",
                                        "constraints_b64", "signature_b64",
                                        "side_effect", "call_kind"))


def reachable_forms(start, callees, direct):
    seen = set()
    forms = set()
    pending = [start]
    while pending:
        ident = pending.pop()
        if ident in seen:
            continue
        seen.add(ident)
        forms.update(direct.get(ident, ()))
        pending.extend(callees[ident])
    return forms


def full_catalog(base_table, forms, output):
    base = rows(base_table)
    columns = tuple(base[0])
    known = {key(row) for row in base}
    added = {}
    with forms.open() as stream:
        for kind, asm, constraints, signature, _, effect, call in csv.reader(
                stream, delimiter="\t"):
            if kind == "module_asm":
                continue
            form = kind, asm, constraints, signature, effect, call
            if form in known:
                continue
            if form in added:
                added[form]["sites"] += 1
                continue
            decoded = [base64.b64decode(value).decode(errors="replace")
                       for value in (asm, constraints, signature)]
            added[form] = dict(zip(columns, (
                str(len(base) + len(added) + 1), kind, family(kind, decoded[0]),
                asm, constraints, signature, effect, call, 1, 0, 0,
                lowering(kind, *decoded, call))))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(base)
        writer.writerows(added.values())
    return len(added)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executed", required=True, type=Path)
    parser.add_argument("--census", required=True, type=Path,
                        help="saved vmlinux whole-kernel census directory")
    parser.add_argument("--base-table", type=Path,
                        help="measured x86 form table, extended with exact LTO forms")
    parser.add_argument("--strict-table", type=Path,
                        help="use this exact committed lowering table without extension")
    parser.add_argument("--same-image", action="store_true")
    parser.add_argument("--generator", type=Path, default=ROOT /
                        "tools/componentizer/plan/koperation_generate.py",
                        help="KOperation generator from the selected pass revision")
    parser.add_argument("--mc-lifter-probe", type=Path,
                        help="MC form probe from the selected pass revision")
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path,
                        help="raw per-function and per-form TSV directory")
    args = parser.parse_args()
    if not args.base_table and not args.strict_table:
        parser.error("provide --base-table or --strict-table")
    args.out.mkdir(parents=True, exist_ok=True)
    operation = runpy.run_path(str(args.generator))["operation"]
    functions = rows(args.census / "inventory/functions.tsv")
    traced = rows(args.executed)
    if args.strict_table:
        table_path = args.strict_table.resolve()
        added = 0
    else:
        added = full_catalog(args.base_table, args.census / "whole-forms.tsv",
                             args.out / "whole-form-catalog.tsv")
        subprocess.run([sys.executable, str(args.generator),
                        "--table", str(args.out / "whole-form-catalog.tsv"),
                        "--out", str(args.out / "generator"),
                        *(["--mc-lifter-probe", str(args.mc_lifter_probe)]
                          if args.mc_lifter_probe else [])], check=True)
        table_path = args.out / "generator/lowering-table.tsv"
    table = rows(table_path)
    rules = {key(row): row["lowering"] for row in table}
    by_name = {row["function"]: int(row["id"]) for row in functions}
    callees = [tuple(int(x) for x in row["internal_callees"].split(",") if x)
               for row in functions]
    direct = defaultdict(set)
    form_info = {}
    with (args.census / "whole-forms.tsv").open() as stream:
        for kind, asm, constraints, signature, name, effect, call in csv.reader(
                stream, delimiter="\t"):
            form = (kind, asm, constraints, signature, effect, call)
            if kind == "module_asm" or (kind == "asm" and not asm) or \
                    name not in by_name or \
                    rules.get(form, "unmapped") != "unmapped":
                continue
            direct[by_name[name]].add(form)
            form_info[form] = (kind, asm, constraints, signature, effect, call)

    affected = Counter()
    events = Counter()
    sole = Counter()
    direct_hits = Counter()
    baseline = Counter()
    current = Counter()
    exact = [row for row in traced if row["join"] == "exact" and
             row["function"] in by_name]
    if len(exact) != sum(row["join"] == "exact" for row in traced):
        raise RuntimeError("exact trace symbol absent from the saved inventory")
    for row in exact:
        baseline[row["first_failure"]] += 1
    baseline_released = 0
    newly_blocked = 0
    with (args.out / "executed-frontier.tsv").open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("function", "events", "subsystem", "baseline_failure",
                         "current_unmapped_forms", "sole_form_sha256"))
        for row in exact:
            ident = by_name[row["function"]]
            forms = reachable_forms(ident, callees, direct)
            current["blocked" if forms else "clear"] += 1
            if row["first_failure"] == "unmapped_x86_operation" and not forms:
                baseline_released += 1
            elif row["first_failure"] != "unmapped_x86_operation" and forms:
                newly_blocked += 1
            for form in forms:
                affected[form] += 1
                events[form] += int(row["events"])
            for form in direct.get(ident, ()):
                direct_hits[form] += 1
            unique = next(iter(forms)) if len(forms) == 1 else None
            if unique:
                sole[unique] += 1
            writer.writerow((row["function"], row["events"], row["subsystem"],
                             row["first_failure"], len(forms),
                             hashlib.sha256("\t".join(unique).encode()).hexdigest()[:16]
                             if unique else ""))

    ranked = sorted(affected, key=lambda form: (-affected[form],
                                                 -sole[form], form))
    summaries = []
    with (args.out / "forms.tsv").open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("form_sha256", "family", "semantic_class", "status",
                         "affected_executed", "sole_form_executed", "trace_events",
                         "direct_executed", "asm_excerpt"))
        for form in ranked:
            kind, asm_b64, constraints, signature, effect, call = form
            asm = base64.b64decode(asm_b64).decode(errors="replace")
            category = family(kind, asm)
            semantic, status = operation({
                "kind": kind, "asm_or_intrinsic_b64": asm_b64,
                "constraints_b64": constraints, "signature_b64": signature,
                "family": category, "lowering": "unmapped"})
            digest = hashlib.sha256("\t".join(form).encode()).hexdigest()[:16]
            record = (digest, category, semantic, status, affected[form],
                      sole[form], events[form], direct_hits[form],
                      " ".join(asm.split())[:100])
            writer.writerow(record)
            summaries.append(record)

    table_hash = hashlib.sha256(table_path.read_bytes()).hexdigest()
    single_count = sum(sole.values())
    lines = ["# BusyBox x86 operation frontier", "",
             f"Exact trace-to-LTO joins: **{len(exact):,}**. With the selected "
             f"KOperation table, **{current['blocked']:,}** have "
             "at least one unmapped x86 form in their same-IR direct-call "
             f"closure; **{current['clear']:,}** have none. In the saved "
             f"baseline, **{baseline['unmapped_x86_operation']:,}** of these "
             "were marked `unmapped_x86_operation`. "
             f"Relative to that baseline, **{baseline_released}** clear the "
             f"x86 preflight and **{newly_blocked}** enter it under the selected "
             "table; these are preflight changes only. "
             f"**{single_count}** functions have exactly one distinct "
             "unmapped form across the closure.", "",
             "## Single-form opportunities", "",
             "| Exact form SHA-256 | KOperation class | Sole form | Affected functions | Directly executed | Assembly excerpt |",
             "| --- | --- | ---: | ---: | ---: | --- |"]
    for digest, category, semantic, status, count, single, hits, direct_count, asm in sorted(
            summaries, key=lambda item: (-item[5], -item[7], -item[4]))[:15]:
        if not single:
            break
        lines.append(f"| `{digest}` | `{semantic}:{status}` | {single:,} | "
                     f"{count:,} | {direct_count:,} | `{asm[:65]}` |")
    lines += ["", "## Widest overlapping forms", "",
              "| Exact form SHA-256 | KOperation class | Affected functions | Trace events | Directly executed |",
              "| --- | --- | ---: | ---: | ---: |"]
    for digest, category, semantic, status, count, single, hits, direct_count, _ in summaries[:10]:
        lines.append(f"| `{digest}` | `{semantic}:{status}` | {count:,} | "
                     f"{hits:,} | {direct_count:,} |")
    lines += ["", "`Affected functions` counts exact-joined traced functions "
              "that can reach an unmapped form. Forms overlap across closures. "
              "`Sole form` counts functions whose entire direct-call closure "
              "contains only this one distinct unmapped form; clearing it "
              "would clear their x86 preflight only. Trace events are workload "
              "frequency, not a verifier or performance forecast. Direct calls "
              "outside this LTO link unit and indirect calls are excluded.", "",
              ("The exact committed lowering table was used without form "
               "extension. " if args.strict_table else
               f"The measured base table was extended with **{added:,}** "
               "additional exact forms from the LTO IR before KOperation "
               "generation. ") +
              f"Lowering table SHA-256: `{table_hash}`. Source: "
              "the linked vmlinux inventory and the real 4-vCPU "
              "BusyBox KVM trace. " +
              ("Trace and LTO use the same image. " if args.same_image else
               "Trace and LTO images differ, so exact joins are comparative. ") +
              "No new BPF codegen, "
              "verifier, or execution outcome is claimed. Arena compat "
              "isolation is not verification.", "",
              f"Raw per-function and exact-form rows: `{args.out}`.", ""]
    args.report.write_text("\n".join(lines))
    print(f"exact={len(exact)} current_blocked={current['blocked']} "
          f"baseline_blocked={baseline['unmapped_x86_operation']} "
          f"forms={len(ranked)}")


if __name__ == "__main__":
    main()
