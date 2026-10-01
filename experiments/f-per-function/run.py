#!/usr/bin/env python3
"""Build paired BPF units from unchanged Linux C, then load each in one KVM guest."""
import argparse
import json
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--image", type=pathlib.Path,
                        default=ROOT / ".build/e1-upstream/build/arch/x86/boot/bzImage")
    parser.add_argument("--compile-only", action="store_true")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    plugin = out / "unit_pass.so"
    command = ["sh", str(LANE / "build.sh"), str(plugin)]
    (out / "plugin-command.txt").write_text(shlex.join(command) + "\n")
    if run(command, out / "plugin.log", cwd=ROOT):
        raise SystemExit("LLVM pass build failed")

    cases = []
    for unit in ("eventfd", "pipe", "brd"):
        base = out / unit / "baseline"
        command = [sys.executable, str(ROOT / "tools/componentizer/arch/ebpf/compile.py"),
                   "--source", str(ROOT / "kernel"), "--unit", unit,
                   "--out", str(base)]
        (base.parent / "baseline-command.txt").parent.mkdir(parents=True, exist_ok=True)
        (base.parent / "baseline-command.txt").write_text(shlex.join(command) + "\n")
        if run(command, base.parent / "baseline.log", cwd=ROOT):
            raise SystemExit(f"baseline arch compile failed: {unit}")
        names = re.findall(r'^define\s+[^@\n]+@([\w.$]+)\(',
                           (base / f"{unit}.ll").read_text(), re.M)
        (base.parent / "functions.txt").write_text("\n".join(names) + "\n")
        for name in names:
            for mode in ("closure", "function"):
                case_dir = out / unit / mode / name
                command = [sys.executable,
                           str(ROOT / "tools/componentizer/arch/ebpf/compile.py"),
                           "--source", str(ROOT / "kernel"), "--unit", unit,
                           "--out", str(case_dir), "--plugin", str(plugin),
                           "--f-mode", mode, "--f-function", name, "--object"]
                case_dir.mkdir(parents=True, exist_ok=True)
                (case_dir / "run-command.txt").write_text(shlex.join(command) + "\n")
                rc = run(command, case_dir / "driver.log", cwd=ROOT)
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
        if run(command, out / "kvm-driver.log", cwd=ROOT):
            raise SystemExit("KVM run failed; see kvm-driver.log and guest.log")
        command = [sys.executable, str(LANE / "summarize.py"), str(out)]
        if run(command, out / "summary-driver.log", cwd=ROOT):
            raise SystemExit("summary failed")
    print(out)


if __name__ == "__main__":
    main()
