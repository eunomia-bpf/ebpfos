#!/usr/bin/env python3
"""Build paired BPF units from unchanged Linux C, then load each in one KVM guest."""
import argparse
import json
import os
import pathlib
import re
import shlex
import subprocess
import sys


ROOT = pathlib.Path(__file__).resolve().parents[2]
LANE = pathlib.Path(__file__).resolve().parent


def run(command, log, **kwargs):
    with log.open("w") as output:
        return subprocess.run(command, stdout=output, stderr=subprocess.STDOUT,
                              **kwargs).returncode


def source_functions(ir, unit):
    """Select definitions attributed by clang debug info to the target C file."""
    metadata = dict(re.findall(r"^!(\d+) = (.*)$", ir, re.M))
    names = []
    for name, debug_id in re.findall(
            r"^define [^\n]*?@([\w.$]+)\([^\n]*?!dbg !(\d+)", ir, re.M):
        subprogram = metadata.get(debug_id, "")
        file_match = re.search(r"\bfile: !(\d+)", subprogram)
        file_node = metadata.get(file_match.group(1), "") if file_match else ""
        filename = re.search(r'filename: "([^"]+)"', file_node)
        if filename and pathlib.PurePosixPath(filename.group(1)).name == unit + ".c":
            names.append(name)
    return names


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--image", type=pathlib.Path,
                        default=ROOT / ".build/e1-upstream/build/arch/x86/boot/bzImage")
    parser.add_argument("--compile-only", action="store_true")
    parser.add_argument("--source-inventory", action="store_true",
                        help="include target definitions normally inlined at -O2")
    parser.add_argument("--scoped-imports", action="store_true",
                        help="apply Z's generic typed import pass before unit extraction")
    parser.add_argument("--l1", action="store_true",
                        help="load as admitted sleepable syscall components")
    parser.add_argument("--poll-route", action="store_true",
                        help="route typed poll-table callbacks through the L1 poll effect")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    plugin = out / "unit_pass.so"
    command = ["sh", str(LANE / "build.sh"), str(plugin)]
    (out / "plugin-command.txt").write_text(shlex.join(command) + "\n")
    if run(command, out / "plugin.log", cwd=ROOT):
        raise SystemExit("LLVM pass build failed")
    scoped_plugin = None
    if args.scoped_imports:
        scoped_plugin = out / "componentizer_pass.so"
        command = ["sh", str(ROOT / "tools/componentizer/build.sh"),
                   str(scoped_plugin)]
        (out / "scoped-plugin-command.txt").write_text(shlex.join(command) + "\n")
        if run(command, out / "scoped-plugin.log", cwd=ROOT):
            raise SystemExit("scoped import pass build failed")

    cases = []
    for unit in ("eventfd", "pipe", "brd"):
        base = out / unit / "baseline"
        command = [sys.executable, str(ROOT / "tools/componentizer/arch/ebpf/compile.py"),
                   "--source", str(ROOT / "kernel"), "--unit", unit,
                   "--out", str(base)]
        if args.source_inventory:
            command.append("--preserve-functions")
        (base.parent / "baseline-command.txt").parent.mkdir(parents=True, exist_ok=True)
        (base.parent / "baseline-command.txt").write_text(shlex.join(command) + "\n")
        if run(command, base.parent / "baseline.log", cwd=ROOT):
            raise SystemExit(f"baseline arch compile failed: {unit}")
        ir = (base / f"{unit}.ll").read_text()
        names = (source_functions(ir, unit) if args.source_inventory else
                 re.findall(r'^define\s+[^@\n]+@([\w.$]+)\(', ir, re.M))
        (base.parent / "functions.txt").write_text("\n".join(names) + "\n")
        for name in names:
            for mode in ("closure", "function"):
                case_dir = out / unit / mode / name
                command = [sys.executable,
                           str(ROOT / "tools/componentizer/arch/ebpf/compile.py"),
                           "--source", str(ROOT / "kernel"), "--unit", unit,
                           "--out", str(case_dir)]
                if scoped_plugin:
                    command += ["--plugin", str(scoped_plugin), "--imports"]
                command += ["--plugin", str(plugin), "--f-mode", mode,
                            "--f-function", name, "--object"]
                if args.source_inventory:
                    command.append("--preserve-functions")
                if args.l1:
                    command += ["--f-entry-section", "syscall"]
                case_dir.mkdir(parents=True, exist_ok=True)
                (case_dir / "run-command.txt").write_text(shlex.join(command) + "\n")
                env = os.environ.copy()
                if args.poll_route:
                    env["F_ROUTE_POLL"] = "1"
                rc = run(command, case_dir / "driver.log", cwd=ROOT, env=env)
                obj = case_dir / f"{unit}.o"
                row = {"unit": unit, "function": name, "mode": mode,
                       "compile_rc": rc, "object": str(obj) if obj.exists() else None}
                if obj.exists():
                    nm = subprocess.run(["llvm-nm", "-u", str(obj)],
                                        capture_output=True, text=True)
                    (case_dir / "undefined.txt").write_text(nm.stdout + nm.stderr)
                    row["undefined"] = [line.split()[-1] for line in nm.stdout.splitlines()
                                        if line.strip()]
                cases.append(row)
                print(f"{unit} {name} {mode}: compile={rc}", flush=True)
    (out / "cases.json").write_text(json.dumps(cases, indent=2) + "\n")
    if not args.compile_only:
        command = ["sh", str(LANE / "run-kvm.sh"), str(out), str(args.image.resolve())]
        (out / "kvm-command.txt").write_text(shlex.join(command) + "\n")
        env = os.environ.copy()
        if args.l1:
            env["F_USE_L1"] = "1"
        if run(command, out / "kvm-driver.log", cwd=ROOT, env=env):
            raise SystemExit("KVM run failed; see kvm-driver.log and guest.log")
        command = [sys.executable, str(LANE / "summarize.py"), str(out)]
        if run(command, out / "summary-driver.log", cwd=ROOT):
            raise SystemExit("summary failed")
    print(out)


if __name__ == "__main__":
    main()
