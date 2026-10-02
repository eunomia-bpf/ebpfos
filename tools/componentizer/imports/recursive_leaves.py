#!/usr/bin/env python3
"""Close one unresolved same-build C dependency of a donor-edge leaf."""

import argparse
import csv
import os
from pathlib import Path
import re
import subprocess

from compile_in import compile_commands, compile_ir, linked_objects, symbol_index
from trial import module_assembly, writable_definitions


def run(command, log, env=None):
    with log.open("w") as stream:
        return subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT,
                              env=env).returncode == 0


def undefined(ir, out):
    bc = out.with_suffix(".bc")
    if not run(["llvm-as", ir, "-o", bc], out.with_suffix(".as.log")):
        return None
    return {line.split()[-1] for line in
            subprocess.check_output(["llvm-nm", "-u", bc], text=True).splitlines()}


def unsafe(ir):
    text = ir.read_text()
    if writable_definitions(text):
        return "writable_state"
    if module_assembly(text) or " asm " in text or "@llvm.x86." in text:
        return "machine_operation"
    if re.search(r"\b(?:call|invoke|callbr)\b[^@\n]*\s%[-\w.]+\(", text):
        return "indirect_call"
    return ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--prior", type=Path, required=True,
                        help="closed-leaves.tsv from the prior discovery")
    parser.add_argument("--plugin", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build, out = args.build.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    prior_path = args.prior.resolve()
    prior = list(csv.DictReader(prior_path.open(), delimiter="\t"))
    known = {row["import"] for row in prior}
    closed = {row["import"] for row in prior if row["status"] == "closed_c"}
    slices = prior_path.parent / "slices"
    candidates = []
    for row in prior:
        if row["status"] != "external_reference":
            continue
        obj = Path(row["object"])
        ir = slices / obj.relative_to(build).with_suffix("") / (row["import"] + ".ll")
        deps = undefined(ir, out / "candidate")
        if deps is None or len(deps - known) != 1 or not deps & known <= closed:
            continue
        if unsafe(ir):
            continue
        candidates.append((row, ir, next(iter(deps - known))))
    dependencies = {name for _, _, name in candidates}
    commands = compile_commands(build)
    owners = symbol_index(commands, dependencies, linked_objects(build))
    provider_slices = {}
    provider_status = {}
    for name in sorted(dependencies):
        matches = owners[name]
        if len(matches) != 1:
            provider_status[name] = "ambiguous_c" if matches else "no_same_build_c"
            continue
        obj = next(iter(matches))
        _, _, ir, status = compile_ir(build, out, obj, *commands[obj])
        if status != "compiled":
            provider_status[name] = status
            continue
        target = out / "slices" / obj.relative_to(build).with_suffix("") / (name + ".ll")
        target.parent.mkdir(parents=True, exist_ok=True)
        env = {**os.environ, "U_PROVIDER_ROOTS": name}
        if not run(["opt", "-load-pass-plugin=" + str(args.plugin.resolve()),
                    "-passes=u-provider-closure,globaldce,u-global-subprograms,verify",
                    "-S", ir, "-o", target], target.with_suffix(".log"), env):
            provider_status[name] = "slice_failed"
            continue
        deps = undefined(target, out / "provider")
        provider_status[name] = ("closed_c" if deps == set() and not unsafe(target)
                                 else "external_reference" if deps else
                                 unsafe(target) or "assemble_failed")
        if provider_status[name] == "closed_c":
            provider_slices[name] = target
    promotions = {}
    with (out / "promotions.tsv").open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("import", "dependency", "status"))
        for row, parent, dependency in candidates:
            status = provider_status[dependency]
            if status == "closed_c":
                target = out / "closures" / (row["import"] + ".ll")
                target.parent.mkdir(parents=True, exist_ok=True)
                if not run(["llvm-link", parent, provider_slices[dependency],
                            "-S", "-o", target], target.with_suffix(".log")):
                    status = "link_failed"
                elif undefined(target, out / "combined") != set() or unsafe(target):
                    status = "closure_not_closed"
                else:
                    promotions[row["import"]] = target
            writer.writerow((row["import"], dependency, status))
    with (out / "closed-leaves.tsv").open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=prior[0].keys(), delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        for row in prior:
            if row["import"] in promotions:
                row = dict(row, ir=str(promotions[row["import"]]), status="closed_c")
            writer.writerow(row)
    print(f"one_hop_candidates={len(candidates)} providers={len(dependencies)} "
          f"promoted={len(promotions)}")


if __name__ == "__main__":
    main()
