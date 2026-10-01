#!/usr/bin/env python3
"""Classify first BPF register-constraint failures from a whole-tree round.

This is a report on saved compiler diagnostics, not a lowering rule. The
source-location cookie in each llc error points at the original inline asm
call in the saved LLVM IR, even after the IR has been retargeted to BPF.
"""
import argparse
import collections
import csv
import gzip
import pathlib
import re


ERROR = re.compile(r"couldn't allocate output register for constraint '([^']+)' at line (\d+)")
LOCATION = re.compile(r"!(\d+) = !\{i64 (\d+)(?:,|\})")
ASM = re.compile(r'\basm (?:sideeffect )?"((?:\\.|[^"\\])*)"')


def semantic_class(assembly, call):
    if "lock cmpxchgq" in assembly and re.search(r"\bcall ptr asm\b", call):
        return "atomic_cmpxchg64_pointer"
    if "__put_user_" in assembly:
        return "user_access_put"
    if "decl %gs:" in assembly:
        return "percpu_decrement_flag"
    if "rep stosb" in assembly:
        return "memory_set_cpu_feature"
    if "xchgb" in assembly:
        return "atomic_exchange8"
    return "unclassified"


def first_failure(component, root):
    unit = root / "components" / component.replace(":", "_")
    match = ERROR.search((unit / "codegen.log").read_text(errors="replace"))
    if not match:
        raise ValueError(f"no register-constraint diagnostic: {component}")
    constraint, cookie = match.groups()
    ir = unit / "bound.ll.gz"
    if not ir.exists():
        ir = unit / "lowered.ll.gz"
    with gzip.open(ir, "rt", errors="replace") as stream:
        lines = stream.readlines()
    metadata = next((m.group(1) for line in lines
                     if (m := LOCATION.match(line)) and m.group(2) == cookie), None)
    if metadata is None:
        raise ValueError(f"no LLVM source-location cookie {cookie}: {component}")
    call = next((line for line in lines if re.search(r"!srcloc !" + metadata + r"\b", line) and
                 " asm " in line), None)
    if call is None:
        raise ValueError(f"no LLVM asm call for cookie {cookie}: {component}")
    asm = ASM.search(call)
    if asm is None:
        raise ValueError(f"cannot parse LLVM asm for cookie {cookie}: {component}")
    return constraint, semantic_class(asm.group(1), call), asm.group(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coverage", type=pathlib.Path, required=True)
    parser.add_argument("--round", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args()
    with args.coverage.open() as stream:
        components = [row["component"] for row in csv.DictReader(stream, delimiter="\t")
                      if row["stop_reason"] == "x86_register_constraint"]
    args.out.mkdir(parents=True, exist_ok=True)
    counts = collections.Counter()
    units = collections.defaultdict(set)
    with (args.out / "register-frontier.tsv").open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("component", "constraint", "semantic_class", "asm_excerpt"))
        for component in components:
            constraint, kind, asm = first_failure(component, args.round)
            counts[kind] += 1
            units[kind].add(component.split(":", 1)[0])
            writer.writerow((component, constraint, kind, " ".join(asm.split())[:120]))
    with (args.out / "register-classes.tsv").open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("semantic_class", "components", "source_units"))
        writer.writerows((kind, count, len(units[kind]))
                         for kind, count in counts.most_common())
    print(f"register_stops={len(components)} classes={len(counts)} " +
          " ".join(f"{kind}={count}" for kind, count in counts.most_common()))


if __name__ == "__main__":
    main()
