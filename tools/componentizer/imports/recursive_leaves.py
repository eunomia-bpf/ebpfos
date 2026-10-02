#!/usr/bin/env python3
"""Close direct same-build C dependencies of donor-edge leaves."""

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
    parser.add_argument("--candidate-slices", type=Path,
                        help="original same-build C slices when chaining passes")
    parser.add_argument("--plugin", type=Path, required=True)
    parser.add_argument("--max-direct-dependencies", type=int, default=1,
                        help="discovery breadth per parent slice")
    parser.add_argument("--allow-donor-frontier", action="store_true",
                        help="include state-free C with unresolved donor calls")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build, out = args.build.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    prior_path = args.prior.resolve()
    prior = list(csv.DictReader(prior_path.open(), delimiter="\t"))
    known = {row["import"] for row in prior}
    closed = {row["import"] for row in prior if row["status"] == "closed_c"}
    slices = (args.candidate_slices or prior_path.parent / "slices").resolve()
    if not slices.is_dir():
        parser.error(f"candidate slices missing: {slices}")
    candidates = []
    for row in prior:
        if row["status"] != "external_reference":
            continue
        obj = Path(row["object"])
        ir = slices / obj.relative_to(build).with_suffix("") / (row["import"] + ".ll")
        deps = undefined(ir, out / "candidate")
        missing = deps - known if deps is not None else set()
        if (not missing or len(missing) > args.max_direct_dependencies or
                not deps & known <= closed):
            continue
        if unsafe(ir):
            continue
        candidates.append((row, ir, tuple(sorted(missing))))
    dependencies = {name for _, _, missing in candidates for name in missing}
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
        risk = unsafe(target)
        if deps is None:
            provider_status[name] = risk or "assemble_failed"
        else:
            provider_status[name] = risk or ("donor_c" if deps else "closed_c")
        if provider_status[name] == "closed_c" or (
                args.allow_donor_frontier and provider_status[name] == "donor_c"):
            provider_slices[name] = target
    promotions = {}
    statuses = {}
    for row, parent, missing in candidates:
        failed = [name for name in missing if name not in provider_slices]
        status = provider_status[failed[0]] if failed else "closed_c"
        if not failed:
            target = out / "closures" / (row["import"] + ".ll")
            target.parent.mkdir(parents=True, exist_ok=True)
            if not run(["llvm-link", parent,
                        *(provider_slices[name] for name in missing),
                        "-S", "-o", target], target.with_suffix(".log")):
                status = "link_failed"
            else:
                remaining = undefined(target, out / "combined")
                risk = unsafe(target)
                if remaining is None or risk or (remaining and not args.allow_donor_frontier):
                    status = risk or "closure_not_closed"
                else:
                    status = "donor_c" if remaining else "closed_c"
            if status in ("closed_c", "donor_c"):
                promotions[row["import"]] = Path(row["object"])
        statuses[row["import"]] = status
    bundles = {}
    for obj in sorted(set(promotions.values())):
        roots = {row["import"] for row in prior if row["object"] == str(obj)
                 and (row["status"] == "closed_c" or row["import"] in promotions)}
        source = prior_path.parent / "providers" / obj.relative_to(build).with_suffix(".ll")
        if not source.exists():
            _, _, source, status = compile_ir(build, out, obj, *commands[obj])
            if status != "compiled":
                for name in roots & promotions.keys():
                    statuses[name] = status
                continue
        target = out / "bundles" / obj.relative_to(build).with_suffix(".ll")
        target.parent.mkdir(parents=True, exist_ok=True)
        selected = target.with_suffix(".roots.ll")
        env = {**os.environ, "U_PROVIDER_ROOTS": ",".join(sorted(roots))}
        support = sorted({provider_slices[name] for row, _, missing in candidates
                          if row["import"] in roots & promotions.keys()
                          for name in missing})
        ok = (run(["opt", "-load-pass-plugin=" + str(args.plugin.resolve()),
                   "-passes=u-provider-closure,globaldce,u-global-subprograms,verify",
                   "-S", source, "-o", selected], selected.with_suffix(".log"), env)
              and run(["llvm-link", selected, *support, "-S", "-o", target],
                      target.with_suffix(".log"))
              and not unsafe(target))
        remaining = undefined(target, out / "bundle") if ok else None
        ok = ok and remaining is not None and (args.allow_donor_frontier or not remaining)
        if ok:
            bundles[obj] = (target, roots)
            for name in roots & promotions.keys():
                statuses[name] = "donor_c" if remaining else "closed_c"
        else:
            for name in roots & promotions.keys():
                statuses[name] = "bundle_not_closed"
    with (out / "promotions.tsv").open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("import", "dependency", "status"))
        for row, _, missing in candidates:
            writer.writerow((row["import"], ",".join(missing), statuses[row["import"]]))
    with (out / "closed-leaves.tsv").open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=prior[0].keys(), delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        for row in prior:
            bundle = bundles.get(Path(row["object"])) if row["object"] else None
            if bundle and row["import"] in bundle[1]:
                row = dict(row, ir=str(bundle[0]),
                           status=statuses.get(row["import"], row["status"]))
            writer.writerow(row)
    print(f"direct_candidates={len(candidates)} providers={len(dependencies)} "
          f"promoted={sum(statuses[name] in ('closed_c', 'donor_c') for name in promotions)}")


if __name__ == "__main__":
    main()
