#!/usr/bin/env python3
"""Admit a completed package-only batch in one stock-verifier KVM guest."""

import argparse
import csv
import os
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[3]


def package_for(row):
    for evidence in row["evidence"].split(";"):
        is_x86 = "/packages-x86/" in f"/{evidence}/"
        if (row["package_frontend"] == "x86") != is_x86:
            continue
        package = ROOT / evidence / "package"
        if (package / "provider.bpf.o").exists():
            return package
    raise ValueError(f"no built package for {row['candidate']}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--build", type=Path, default=ROOT / ".build/kernel-x86_64")
    args = parser.parse_args()
    rows = list(csv.DictReader(args.input.open(), delimiter="\t"))
    packages = list(dict.fromkeys(package_for(row) for row in rows
                                  if row["package_compile"] == "pass"))
    run = args.run.resolve()
    run.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, M3_RUN=str(run), M3_BUILD=str(args.build.resolve()))
    with (run / "batch-runner.log").open("w") as log:
        result = subprocess.run(
            ["sh", str(ROOT / "experiments/modules/batch/run-admission-kvm.sh"),
             *map(str, packages)], cwd=ROOT, env=env,
            stdout=log, stderr=subprocess.STDOUT)
    guest = (run / "guest.log").read_text(errors="replace")
    outcomes = {int(index): status.lower() for status, index in re.findall(
        r"^M3_BATCH_LOAD_(PASS|FAIL) name=(\d+)-", guest, re.M)}
    positions = {package: index for index, package in enumerate(packages)}
    for row in rows:
        if row["package_compile"] != "pass":
            continue
        row["evidence"] += ";" + str((run / "guest.log").relative_to(ROOT))
        status = outcomes.get(positions[package_for(row)])
        row["load"] = status or "not_run"
        if status == "pass" and row["first_failure"] == "not_kvm_loaded":
            row["first_failure"] = "takeover_not_run"
        elif status == "fail":
            row["first_failure"] = "load_failure"
        elif status is None:
            row["first_failure"] = "guest_or_loader_failure"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="") as output:
        writer = csv.DictWriter(output, delimiter="\t", fieldnames=rows[0].keys(),
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"packages={len(packages)} loaded={sum(value == 'pass' for value in outcomes.values())} "
          f"candidate_rows={sum(row['load'] == 'pass' for row in rows)} "
          f"guest_rc={result.returncode}")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
