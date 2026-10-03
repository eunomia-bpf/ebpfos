#!/usr/bin/env python3
"""Rerun the preserved BusyBox execution set against one LTO image in KVM."""

import argparse
import csv
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from canonical import LANE, selection  # noqa: E402
sys.path.insert(0, str(ROOT / "tools/componentizer/whole_kernel"))
from run import snapshot_plugin, snapshot_mc_probe  # noqa: E402


def command(argv, *, output=None, env=None):
    subprocess.run([str(arg) for arg in argv], cwd=ROOT, env=env,
                   stdout=output, check=True)


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ir", type=Path, required=True)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--executed", type=Path, default=ROOT /
                        "experiments/m2-busybox-set/canonical-executed.tsv")
    parser.add_argument("--bound-pairs", type=Path, default=ROOT /
                        "results/u-imports-final-20261001/pairs.tsv")
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    manifest, canonical_names = selection()
    if args.executed.resolve() != (LANE / manifest["functions"]).resolve():
        parser.error("only the canonical matching-image function table is supported")
    command([sys.executable, LANE / "canonical.py", "--image", args.image,
             "--ir", args.ir])
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                       text=True).strip()
    (out / "revision.txt").write_text(revision + "\n")

    splitter = out / "split"
    command(["sh", ROOT / "tools/componentizer/whole_kernel/build.sh", splitter])
    inventory = out / "inventory"
    command([splitter, "--input", args.ir.resolve(), "--out", inventory])
    functions = rows(inventory / "functions.tsv")
    names = {}
    for row in functions:
        names.setdefault(row["function"], []).append(row)
    executed = rows(args.executed)
    selected = [row for row in executed if len(names.get(row["function"], ())) == 1]
    if len(selected) != len(canonical_names):
        raise RuntimeError(f"canonical join has {len(selected)}/{len(canonical_names)} functions")
    with (out / "selection.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=("function", "events", "subsystem",
                                                    "join", "first_failure"),
                                delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in selected:
            writer.writerow({"function": row["function"], "events": row["events"],
                             "subsystem": row["subsystem"], "join": "exact",
                             "first_failure": row.get("baseline_failure", row.get("first_failure", ""))})
    (out / "functions.txt").write_text("".join(
        row["function"] + "\n" for row in selected))
    with (out / "unmatched.txt").open("w") as stream:
        for row in executed:
            if len(names.get(row["function"], ())) != 1:
                stream.write(row["function"] + "\n")
    print(f"selected={len(selected)}/{len(executed)} revision={revision}", flush=True)
    if not selected:
        raise RuntimeError("no preserved execution names join the linked IR")

    plugin = out / "p.so"
    snapshot_plugin(revision, "tools/componentizer/plan/x86_ir_pass.cpp",
                    plugin, out / "p-build.log")
    mc_probe = out / "mc-form-probe"
    snapshot_mc_probe(revision, mc_probe, out / "mc-probe-build.log")
    command(["opt", "-load-pass-plugin=" + str(plugin),
             "-passes=p-x86-inventory", "-disable-output", args.ir.resolve()],
            env={**os.environ, "P_X86_RECORD": str(out / "whole-forms.tsv")})
    generator = out / "koperation_generate.py"
    with generator.open("w") as stream:
        command(["git", "show", revision + ":" +
                 "tools/componentizer/plan/koperation_generate.py"], output=stream)
    frontier = out / "frontier"
    command([sys.executable, ROOT / "experiments/m2-busybox-set/frontier.py",
             "--executed", out / "selection.tsv", "--census", out,
             "--base-table", ROOT / "experiments/p-planner/x86-asm-table.tsv",
             "--generator", generator, "--mc-lifter-probe", mc_probe,
             "--out", frontier,
             "--report", out / "frontier.md", "--same-image"])
    ids = out / "koperation-ids.tsv"
    with ids.open("w") as stream:
        command(["sh", ROOT / "tools/componentizer/plan/koperation_image_ids.sh",
                 args.image.resolve()], output=stream)
    command([sys.executable, ROOT / "tools/componentizer/whole_kernel/run.py",
             "--ir", args.ir.resolve(), "--image", args.image.resolve(),
             "--bound-pairs", args.bound_pairs.resolve(),
             "--p-table", frontier / "generator/lowering-table.tsv",
             "--kop-ids", ids, "--link-unit", "vmlinux", "--out", out / "current",
             "--function-file", out / "functions.txt", "--pass-revision", revision,
             "--preflight", "--normalize-btf-lines", "--pack-defined-abi",
             "--workers", args.workers, "--guest-batch", "100", "--chunk", "100"])
    command([sys.executable, ROOT / "experiments/m2-busybox-set/report-round.py",
             "--raw", out])


if __name__ == "__main__":
    main()
