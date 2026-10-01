#!/usr/bin/env python3
"""Rank all observed machine-operation blockers in a saved codegen round.

The compiler may stop before reporting every error. This reports residual asm
in the saved IR and all diagnostics emitted by llc; it is not a pass forecast.
"""
import argparse
import base64
import collections
import csv
import gzip
import pathlib
import re


ASM = re.compile(r'\b(?:call|callbr)\b[^\n]*?\basm (?:sideeffect )?"((?:\\.|[^"\\])*)"')
BUILTIN = re.compile(r"built-in function '([^']+)' is not supported")


def asm_class(body):
    if body.startswith(".byte 0xb7,"):
        return None  # Pass-generated KOperation sidecar, not residual x86 asm.
    if "ud2" in body:
        return "bug_trap"
    if "__bug_table" in body:
        return "bug_metadata"
    if "__jump_table" in body:
        return "static_branch"
    if "sbb $0,$0" in body and "cmp $1,$2" in body:
        return "compare_mask"
    if "lock " in body and re.search(r"\b(?:andb|orb|xorb|xchgb|cmpxchgb|addb|subb)\b", body):
        return "atomic8"
    if "%gs:" in body or "%fs:" in body:
        return "percpu_or_current"
    if "lock addl" in body and "%rsp" in body:
        return "full_barrier"
    if "__put_user_" in body or "__get_user_" in body:
        return "user_access"
    if "rep stosb" in body:
        return "memory_set_cpu_feature"
    if "cmpxchgq" in body:
        return "atomic64_pointer"
    if "xchgb" in body:
        return "atomic8"
    return "other_machine_asm"


def read_ir(path):
    if path.exists():
        return path.read_text(errors="replace")
    with gzip.open(str(path) + ".gz", "rt", errors="replace") as stream:
        return stream.read()


def observed(row, root):
    unit = root / "components" / row["component"].replace(":", "_")
    ir = unit / "bound.ll"
    if not ir.exists() and not pathlib.Path(str(ir) + ".gz").exists():
        ir = unit / "lowered.ll"
    if not ir.exists() and not pathlib.Path(str(ir) + ".gz").exists():
        return collections.Counter({"pre_codegen_" + row["stop_reason"]: 1}), []
    text = read_ir(ir)
    groups = collections.Counter()
    forms = []
    for match in ASM.finditer(text):
        kind = asm_class(match.group(1))
        if kind:
            groups[kind] += 1
            forms.append((kind, match.group(1)))
    codegen_log = unit / "codegen.log"
    if not codegen_log.exists():
        return groups or collections.Counter({"pre_codegen_" + row["stop_reason"]: 1}), forms
    log = codegen_log.read_text(errors="replace")
    for name in BUILTIN.findall(log):
        groups["unsupported_builtin_" + name] += 1
    for needle, kind in (
        ("too many arguments", "bpf_call_abi"),
        ("only small returns supported", "bpf_return_abi"),
        ("couldn't allocate output register", "x86_register_constraint"),
    ):
        if needle in log:
            groups[kind] += 1
    return groups, forms


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coverage", required=True, type=pathlib.Path)
    parser.add_argument("--round", required=True, type=pathlib.Path)
    parser.add_argument("--out", required=True, type=pathlib.Path)
    args = parser.parse_args()
    with args.coverage.open() as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    args.out.mkdir(parents=True, exist_ok=True)
    components = collections.Counter()
    sites = collections.Counter()
    sources = collections.defaultdict(set)
    by_component = {}
    classified = set()
    form_users = collections.defaultdict(set)
    form_sites = collections.Counter()
    with (args.out / "closure-frontier.tsv").open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("component", "first_stop", "observed_group", "sites_or_diagnostics"))
        for row in rows:
            if row["codegen"] == "pass":
                continue
            groups, forms = observed(row, args.round)
            by_component[row["component"]] = groups
            for form in forms:
                form_users[form].add(row["component"])
                form_sites[form] += 1
            if groups:
                classified.add(row["component"])
            for kind, count in sorted(groups.items()):
                writer.writerow((row["component"], row["stop_reason"], kind, count))
                components[kind] += 1
                sites[kind] += count
                sources[kind].update(row["sources"].split(","))
    with (args.out / "frontier-classes.tsv").open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("observed_group", "components", "source_units", "sites_or_diagnostics"))
        for kind, count in components.most_common():
            writer.writerow((kind, count, len(sources[kind]), sites[kind]))
    with (args.out / "single-group-components.tsv").open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("component", "observed_group", "sites_or_diagnostics"))
        for component, groups in sorted(by_component.items()):
            if len(groups) == 1:
                kind, count = next(iter(groups.items()))
                writer.writerow((component, kind, count))
    with (args.out / "residual-forms.tsv").open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("observed_group", "asm_b64", "components", "sites", "example_component"))
        for (kind, body), users in sorted(form_users.items(),
                                          key=lambda item: (-len(item[1]), item[0])):
            writer.writerow((kind, base64.b64encode(body.encode()).decode(), len(users),
                             form_sites[(kind, body)], min(users)))
    print(f"failed_components={sum(row['codegen'] != 'pass' for row in rows)} "
          f"classified_components={len(classified)} groups={len(components)}")


if __name__ == "__main__":
    main()
