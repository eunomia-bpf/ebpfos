#!/usr/bin/env python3
"""Measure planner candidates with the existing source compiler and KVM fixtures."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
PREFIXES = ("drivers/char/", "drivers/block/", "drivers/net/")
FIELDS = ("kind", "candidate", "source", "shared_build", "compile", "load",
          "takeover", "first_failure", "evidence")
# Existing source-provider KVM fixtures; the batch adds no driver implementation.
FIXTURES = (
    {"name": "char", "targets": {
        "drivers/char/mem.c:null_fops": "M3_SOURCE_TAKEOVER_PASS name=null",
        "drivers/char/mem.c:zero_fops": "M3_SOURCE_TAKEOVER_PASS name=zero",
        "drivers/char/mem.c:full_fops": "M3_SOURCE_TAKEOVER_PASS name=full",
     }, "runner": "experiments/modules/char/run-native-kvm.sh",
     "env": {"M3_SOURCE_PROVIDER": "1", "M3_BUILD": "{build}",
             "M3_RUN": "{run}/char-kvm"}, "verifier": "M3_STOCK_VERIFIER_PASS"},
    {"name": "dummy", "targets": {"drivers/net/dummy": "M2_ORACLE_PASS"},
     "runner": "experiments/modules/net/run-takeover-kvm.sh",
     "env": {"M2_SOURCE_PROVIDER": "1", "M2_BUILD": "{build}",
             "M2_VMLINUX": "{build}/vmlinux", "M2_RUN": "{run}/dummy-kvm"},
     "verifier": "M2_STOCK_VERIFIER_PASS"},
    {"name": "veth", "targets": {"drivers/net/veth": "M2_ORACLE_PASS"},
     "runner": "experiments/modules/net/run-veth-takeover-kvm.sh",
     "env": {"M2_VETH_SOURCE": "1", "M2_BUILD": "{build}",
             "M2_VMLINUX": "{build}/vmlinux", "M2_RUN": "{run}/veth-kvm"},
     "verifier": "M2_STOCK_VERIFIER_PASS"},
)


def source_of(row):
    return row["object"].split(":", 1)[0] + (
        ".c" if row["kind"] == "module" else "")


def module_config(source, config):
    path = ROOT / "kernel" / source
    build = path.parent / "Makefile"
    if not build.exists():
        return "unknown"
    for line in build.read_text().splitlines():
        match = re.search(r"obj-\$\((CONFIG_[A-Z0-9_]+)\)\s*\+?=\s*([^#]+)", line)
        if match and f"{path.stem}.o" in match.group(2).split():
            value = re.search(rf"^{match.group(1)}=([ym])$", config, re.M)
            return value.group(1) if value else "excluded"
    return "unknown"


def first_compile_error(log):
    first = re.search(r"^.*(?:fatal )?error:.*$", log, re.M)
    if not first:
        return "compile_process"
    error = first.group(0)
    context = log[first.start():first.start() + 1800]
    missing = re.search(r"fatal error: ['<](asm/[^'>]+)[>'] file not found", error)
    if missing:
        return "arch_header:" + missing.group(1)
    if "KBUILD_MODNAME" in error or ("expected ')'" in error and
                                       "KBUILD_MODNAME" in context):
        return "kbuild_identity"
    if "CONFIG_" in error:
        return "kbuild_config"
    if any(name in error for name in ("readl_relaxed", "writel_relaxed",
                                     "ioread32", "iowrite32")):
        return "arch_io"
    if "GlobalAddress" in error or "Cannot select" in error or "LLVM ERROR" in error:
        return "bpf_codegen"
    return "c_frontend"


def run_fixture(fixture, run, build):
    folder = run / (fixture["name"] + "-kvm")
    folder.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.update({key: value.format(run=run, build=build)
                for key, value in fixture["env"].items()})
    command = ["sh", str(ROOT / fixture["runner"])]
    (folder / "batch-command.json").write_text(json.dumps(
        {"argv": command, "env": fixture["env"]}, indent=2) + "\n")
    with (folder / "batch-runner.log").open("w") as log:
        try:
            result = subprocess.run(command, cwd=ROOT, env=env,
                                    stdout=log, stderr=subprocess.STDOUT,
                                    timeout=300)
            code = result.returncode
        except subprocess.TimeoutExpired:
            code = 124
    guest = (folder / "guest.log").read_text(errors="replace") if (
        folder / "guest.log").exists() else ""
    runner = (folder / "batch-runner.log").read_text(errors="replace")
    return code, guest, runner


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--build", type=Path,
                        default=ROOT / ".build/kernel-x86_64")
    parser.add_argument("--table", type=Path, required=True)
    parser.add_argument("--compile-only", action="store_true")
    args = parser.parse_args()
    run, build = args.run.resolve(), args.build.resolve()
    if run.exists() and any(run.iterdir()):
        parser.error(f"run directory is not empty: {run}")
    run.mkdir(parents=True, exist_ok=True)
    planner = ROOT / "experiments/p-planner/coverage.tsv"
    shutil.copyfile(planner, run / "planner-coverage.tsv")
    candidates = [row for row in csv.DictReader(planner.open(), delimiter="\t")
                  if row["object"].startswith(PREFIXES)]
    config = (build / ".config").read_text()
    vmlinux_symbols = {line.split()[-1] for line in subprocess.check_output(
        ["nm", "-a", str(build / "vmlinux")], text=True).splitlines()
        if line.split()}
    (run / "inputs.txt").write_text(
        f"planner_sha256={hashlib.sha256(planner.read_bytes()).hexdigest()}\n"
        f"build={build}\n" + subprocess.check_output(
            ["clang", "--version"], text=True).splitlines()[0] + "\n")
    plugin = run / "arena_abi_pass.so"
    with (run / "plugin-build.log").open("w") as log:
        subprocess.run(["sh", str(ROOT / "experiments/modules/net/build-abi-pass.sh"),
                        str(plugin)], cwd=ROOT, stdout=log,
                       stderr=subprocess.STDOUT, check=True)
    compiled = {}
    for row in candidates:
        source = source_of(row)
        if source in compiled:
            continue
        folder = run / "source" / source.removesuffix(".c")
        folder.mkdir(parents=True, exist_ok=True)
        command = [sys.executable,
                   str(ROOT / "tools/componentizer/arch/ebpf/compile-source.py"),
                   source, "--object", "--opt", "2", "--arena-abi", str(plugin),
                   "--out", str(folder)]
        if row["kind"] == "module":
            command += ["--module-name", Path(source).stem]
        (folder / "batch-command.json").write_text(json.dumps(command, indent=2) + "\n")
        with (folder / "batch-runner.log").open("w") as log:
            try:
                result = subprocess.run(command, cwd=ROOT, stdout=log,
                                        stderr=subprocess.STDOUT, timeout=180)
                code = result.returncode
            except subprocess.TimeoutExpired:
                code = 124
        obj = folder / "source.o"
        ok = code == 0 and obj.exists() and obj.read_bytes()[:4] == b"\x7fELF"
        logs = "\n".join(p.read_text(errors="replace") for p in (
            folder / "batch-runner.log", folder / "compile.log",
            folder / "scaffold.log", folder / "arch/rq-offsets.log") if p.exists())
        compiled[source] = (ok, "" if ok else first_compile_error(logs), folder)
        print(f"compile {source}: {'pass' if ok else compiled[source][1]}", flush=True)
    fixture_results = {}
    if not args.compile_only:
        for fixture in FIXTURES:
            fixture_results[fixture["name"]] = run_fixture(fixture, run, build)
            print(f"kvm {fixture['name']}: rc={fixture_results[fixture['name']][0]}",
                  flush=True)
    rows = []
    for row in candidates:
        source = source_of(row)
        ok, problem, folder = compiled[source]
        shared = (module_config(source, config) if row["kind"] == "module"
                  else "vmlinux" if row["object"].split(":", 1)[1] in vmlinux_symbols
                  else "absent_from_vmlinux")
        result = dict(kind=row["kind"], candidate=row["object"], source=source,
                      shared_build=shared, compile="pass" if ok else "fail",
                      load="not_run", takeover="not_run", first_failure="",
                      evidence=str(folder.relative_to(ROOT)))
        fixture = next((item for item in FIXTURES if row["object"] in item["targets"]), None)
        if fixture and fixture["name"] in fixture_results:
            code, guest, runner = fixture_results[fixture["name"]]
            result["evidence"] += ";" + str((run / (fixture["name"] + "-kvm")).relative_to(ROOT))
            result["load"] = "pass" if fixture["verifier"] in guest else "fail"
            marker = fixture["targets"][row["object"]]
            result["takeover"] = "pass" if code == 0 and marker in guest else "fail"
            if result["load"] == "fail":
                result["first_failure"] = ("verifier_reject" if "VERIFIER_FAIL" in guest
                    else "fixture_build_or_boot")
            elif result["takeover"] == "fail":
                result["first_failure"] = "kvm_oracle"
        elif not args.compile_only:
            result["first_failure"] = "no_component_package"
        if shared in ("excluded", "absent_from_vmlinux"):
            result["first_failure"] = "not_in_shared_build"
        elif not ok:
            result["first_failure"] = problem
        rows.append(result)
    args.table.parent.mkdir(parents=True, exist_ok=True)
    with args.table.open("w", newline="") as file:
        writer = csv.DictWriter(file, delimiter="\t", fieldnames=FIELDS,
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"candidates={len(rows)} complete={sum(all(row[key] == 'pass' for key in ('compile','load','takeover')) for row in rows)}")


if __name__ == "__main__":
    main()
