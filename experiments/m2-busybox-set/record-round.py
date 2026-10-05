#!/usr/bin/env python3
"""Archive a legacy canonical compiler and synthetic-entry verifier census."""

import argparse
import base64
from collections import Counter
import csv
from functools import cache
import json
from pathlib import Path
import re
import subprocess

from canonical import LANE, digest, selection
from guest_results import enabled_from_log


ROOT = LANE.parents[1]
FORM_KEYS = ("kind", "asm_or_intrinsic_b64", "constraints_b64",
             "signature_b64", "side_effect", "call_kind")
SECTIONS = ("__jump_table", "__bug_table", ".altinstructions",
            "__ex_table", ".static_call", ".smp_locks", ".discard")


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def original_ir(run, inputs):
    origin = run / "indirect-origin.json"
    return json.loads(origin.read_text())["ir"] if origin.exists() else inputs["ir"]


def denied_native_imports(guest_logs):
    """Count load cases rejected for an unregistered native kfunc."""
    denied = set()
    for log in guest_logs:
        current = None
        for line in log.read_text(errors="replace").splitlines():
            begin = re.search(r"F_CASE_BEGIN (\d+)__unit__closure", line)
            object_line = re.search(
                r"(?:^OBJECT |^libbpf: (?:loading object from|license of) )"
                r"/objects/(\d+)__unit__closure\.o", line)
            if begin:
                current = begin.group(1)
            elif object_line and object_line.group(1) != current:
                current = object_line.group(1)
            if "calling kernel function " in line and " is not allowed" in line:
                if current is None:
                    raise SystemExit(f"native import denial has no case: {log}")
                denied.add(current)
            if "F_CASE_END " in line:
                current = None
    return len(denied)


@cache
def encoded_opcode(line):
    if not re.fullmatch(r"\.byte\s+(?:0x[0-9a-fA-F]+\s*,\s*)*0x[0-9a-fA-F]+", line):
        return "unknown"
    values = re.findall(r"0x[0-9a-fA-F]+", line)
    decoded = subprocess.run(
        ["llvm-mc", "-disassemble", "-triple=x86_64"],
        input=" ".join(values) + "\n", text=True, capture_output=True)
    if decoded.returncode == 0:
        op = re.search(r"^\s*([a-z][a-z0-9]*)\b", decoded.stdout, re.M)
        if op and op.group(1) != "text":
            return op.group(1)
    return "unknown"


def operation_label(kind, encoded):
    if kind != "asm":
        return f"{kind}:unmapped"
    asm = base64.b64decode(encoded).decode(errors="replace")
    for section in SECTIONS:
        if section in asm:
            return f"section:{section}"
    for line in asm.splitlines():
        line = line.split("#", 1)[0].strip()
        line = re.sub(r"^(?:[\w.]+:)+\s*", "", line)
        if not line or line.startswith("."):
            if line.startswith(".byte"):
                return f"opcode:{encoded_opcode(line)}"
            continue
        match = re.match(r"(?:lock\s+|rep\s+)?([a-z][a-z0-9]*)\b", line)
        if match:
            return f"opcode:{match.group(1)}"
    return "opcode:unknown"


def x86_residue(run, coverage):
    # Some full-set MC trials deliberately bypass preflight. They have no
    # unmapped_x86_operation first failures or preflight/form inventory.
    if not any(row["first_failure"] == "unmapped_x86_operation"
               for row in coverage):
        return Counter()
    rules = {tuple(row[key] for key in FORM_KEYS): row["lowering"]
             for row in rows(run / "machine-table.tsv")}
    direct = {}
    with (run / "whole-forms.tsv").open(newline="") as stream:
        for kind, asm, constraints, signature, name, effect, call in csv.reader(
                stream, delimiter="\t"):
            if kind == "module_asm" or kind == "asm" and not asm:
                continue
            if rules.get((kind, asm, constraints, signature, effect, call),
                         "unmapped") == "unmapped":
                direct.setdefault(name, operation_label(kind, asm))
    reasons = {row["id"]: row["reason_function"]
               for row in rows(run / "preflight.tsv")}
    result = Counter()
    for row in coverage:
        if row["first_failure"] == "unmapped_x86_operation":
            result[direct.get(reasons.get(row["id"], ""), "unclassified")] += 1
    return result


def composition_summary(log_path, audit, names):
    if not log_path:
        return "composed functions and admission gap unmeasured; "
    log = log_path.read_text(errors="replace")
    if "COMPOSED_GUEST_EXIT 0" not in log:
        raise SystemExit("composed guest has no completed successful result")
    composed = enabled_from_log(log, names)
    source = {row["function"] for row in audit if row["status"] == "source_body"}
    return (f"latest separate route-image composed functions {len(composed)}, "
            f"source-bearing admission count gap {len(source) - len(composed)}, "
            f"source-bearing names awaiting composition {len(source - composed)}, "
            f"overlap {len(source & composed)}; composed raw `{log_path}`; ")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--landing", required=True,
                        help="committed P, U, Q, I, or V change that triggered this rerun")
    parser.add_argument("--previous-run", type=Path,
                        help="preceding full round on this same image and function set")
    parser.add_argument("--hub-table", type=Path,
                        help="preflight hub ranking for this round")
    parser.add_argument("--source-objects", type=Path,
                        help="published selected objects, otherwise use coverage evidence")
    parser.add_argument("--composed-log", type=Path,
                        help="latest completed BusyBox composed guest; label its separate image")
    args = parser.parse_args()
    run = args.run.resolve()
    manifest, names = selection()
    inputs = json.loads((run / "inputs.json").read_text())
    if digest(Path(inputs["image"])) != manifest["image_sha256"] or \
            digest(Path(original_ir(run, inputs))) != manifest["ir_sha256"]:
        raise SystemExit("census image or linked IR differs from canonical set")
    selected = next((run / suffix for suffix in
                     ("root-retry-merged", "abi-memory-merged", "btf-merged")
                     if (run / suffix / "coverage.tsv").exists()), run)
    coverage = rows(selected / "coverage.tsv")
    if len(coverage) != len(names) or {row["function"] for row in coverage} != set(names):
        raise SystemExit("census does not cover exactly the canonical functions")
    if any(row["bpf_codegen"] == "pass" and row["verified"] == "not_run"
           for row in coverage):
        raise SystemExit("compiled objects remain untested in the guest")
    guests = sorted(run.glob("**/guests/*/guest.log"))
    if not guests:
        raise SystemExit("no KVM guest batches")
    for log in guests:
        data = log.read_text(errors="replace")
        if "F_GUEST_END" not in data or \
                (log.parent / "qemu-exit-code.txt").read_text().strip() != "0":
            raise SystemExit(f"incomplete KVM guest batch: {log}")
        if (log.parent / "kernel-image.sha256").read_text().split()[0] != \
                manifest["image_sha256"]:
            raise SystemExit(f"wrong guest image: {log}")
    import_rejections = denied_native_imports(guests)

    landing = subprocess.check_output(
        ["git", "rev-parse", args.landing + "^{commit}"], cwd=ROOT,
        text=True).strip()
    failures = Counter(row["first_failure"] for row in coverage if row["first_failure"])
    split = x86_residue(run, coverage)
    if sum(split.values()) != failures["unmapped_x86_operation"]:
        raise SystemExit("x86 residue split does not add up")
    hub_link = ""
    if args.hub_table:
        hubs = rows(args.hub_table)
        reasons = {row["id"]: row["reason_function"]
                   for row in rows(run / "preflight.tsv")}
        actual = Counter(reasons.get(row["id"], "") for row in coverage
                         if row["first_failure"] == "unmapped_x86_operation")
        expected = {row["blocking_callee"]: int(row["roots_blocked"])
                    for row in hubs}
        if actual != expected:
            raise SystemExit("hub table does not match this round's x86 blockers")
        hub_link = (f"[hub table](hubs/{args.hub_table.name}), "
                    if args.hub_table.parent.resolve() == (LANE / "hubs").resolve()
                    else f"hub table `{args.hub_table}`, ")
    split_path = LANE / "residue" / (landing[:12] + ".tsv")
    split_path.parent.mkdir(exist_ok=True)
    with split_path.open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("opcode_or_section", "functions"))
        writer.writerows(sorted(split.items(), key=lambda item: (-item[1], item[0])))
    compiled = sum(row["bpf_codegen"] == "pass" for row in coverage)
    verified = sum(row["verified"] == "pass" for row in coverage)
    audit_path = run / "source-bodies.tsv"
    audit_command = ["python3", str(LANE / "audit-source-bodies.py"),
                     "--coverage", str(selected / "coverage.tsv"),
                     "--output", str(audit_path)]
    if args.source_objects:
        audit_command += ["--objects", str(args.source_objects)]
    subprocess.run(audit_command, check=True)
    audit = rows(audit_path)
    audit_counts = Counter(row["status"] for row in audit)
    admission_split = (f"source-bearing admissions {audit_counts['source_body']}, "
                       f"probe-only {audit_counts['probe_only']}, "
                       f"other {dict((key, count) for key, count in audit_counts.items() if key not in ('source_body', 'probe_only'))}; ")
    composition = composition_summary(args.composed_log, audit, names)
    baseline = rows(run / "coverage.tsv")
    baseline_compiled = sum(row["bpf_codegen"] == "pass" for row in baseline)
    baseline_verified = sum(row["verified"] == "pass" for row in baseline)
    change = ""
    if args.previous_run:
        previous_run = args.previous_run.resolve()
        previous_inputs = json.loads((previous_run / "inputs.json").read_text())
        if digest(Path(previous_inputs["image"])) != manifest["image_sha256"] or \
                digest(Path(original_ir(previous_run, previous_inputs))) != manifest["ir_sha256"]:
            raise SystemExit("previous round used a different image or linked IR")
        previous = next((previous_run / suffix for suffix in
                         ("root-retry-merged", "abi-memory-merged", "btf-merged")
                         if (previous_run / suffix / "coverage.tsv").exists()),
                        previous_run)
        prior = rows(previous / "coverage.tsv")
        if len(prior) != len(names) or {row["function"] for row in prior} != set(names):
            raise SystemExit("previous round used a different function set")
        before_compiled = sum(row["bpf_codegen"] == "pass" for row in prior)
        before_verified = sum(row["verified"] == "pass" for row in prior)
        change = (f"; vs prior {compiled-before_compiled:+d} compiled / "
                  f"{verified-before_verified:+d} verified")
    residue = ", ".join(f"{name}={count}" for name, count in failures.most_common())
    leading = (", ".join(f"{name}={count}" for name, count in split.most_common(5))
               or "none (0 first failures)")
    driver_file = run / "driver-revision.txt"
    driver = driver_file.read_text().strip()[:12] if driver_file.exists() else "unrecorded"
    feature_hash = inputs.get("section_features_sha256")
    cut = inputs.get("cut_native_callees", False)
    identity = (f"{'per-function cut' if cut else 'whole closure'}, "
                f"pass `{inputs['revision'][:12]}`, driver `{driver}`, "
                f"preflight {'on' if (run / 'preflight.tsv').exists() else 'off'}, "
                f"sections {'on' if inputs.get('section_conventions') else 'off'}"
                + (f", guest features `{feature_hash[:12]}`" if feature_hash else ""))
    native_sites = (f"static native sites: "
                    f"{sum(int(row['native_calls']) for row in coverage if row['bpf_codegen'] == 'pass')} "
                    f"in compiled objects, "
                    f"{sum(int(row['native_calls']) for row in coverage if row['verified'] == 'pass')} "
                    f"in admitted objects; "
                    if cut and not (run / "indirect-origin.json").exists()
                    else "")
    line = (f"- `{landing[:12]}` ({identity}): compiled **{compiled}/{len(names)}**, reported loader admissions "
            f"**{verified}/{len(names)}** (ordinary {baseline_compiled}/{baseline_verified}; "
            f"dead-entry retry {compiled-baseline_compiled:+d}/{verified-baseline_verified:+d})"
            f"{change}; "
            f"first failures: {residue}; x86 opcode/section "
            f"split: {leading} ([all](residue/{split_path.name})); "
            f"{hub_link}"
            f"denied native imports: {import_rejections} load cases; "
            f"{admission_split}{composition}"
            f"{native_sites}"
            f"{len(guests)} four-vCPU KVM batches; raw `{run.relative_to(ROOT)}`. "
            "Arena compat isolates; it does not verify.\n")
    # Synthetic-entry admission is no longer the end-to-end headline.
    status = ROOT / "docs/history/m2-busybox-two-pipeline-20261005.md"
    line = line.replace("(residue/", "(../../experiments/m2-busybox-set/residue/")
    line = line.replace("(hubs/", "(../../experiments/m2-busybox-set/hubs/")
    existing = status.read_text()
    if any(row.startswith(f"- `{landing[:12]}`") for row in existing.splitlines()):
        raise SystemExit("this landing already has a legacy diagnostic round")
    with status.open("a") as stream:
        stream.write(line)
    print(f"landing={landing[:12]} functions={len(names)} bpf={compiled} "
          f"verified={verified} x86={sum(split.values())} "
          f"denied_native_imports={import_rejections}")


if __name__ == "__main__":
    main()
