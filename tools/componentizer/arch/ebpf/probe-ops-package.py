#!/usr/bin/env python3
"""Extract an ops table's local callback closures and list unresolved imports.

This is a package preparation probe, not a loadable component or verifier test.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True)
    parser.add_argument("--table", required=True)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--arena-abi", type=Path, required=True)
    parser.add_argument("--config", action="append", default=[])
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    command = [sys.executable,
               str(ROOT / "tools/componentizer/arch/ebpf/compile-source.py"),
               args.source, "--opt", "0", "--kbuild-build", str(args.build.resolve()),
               "--arena-abi", str(args.arena_abi.resolve()),
               "--out", str(out / "source")]
    for name in args.config:
        command += ["--config", name]
    with (out / "source-runner.log").open("w") as log:
        result = subprocess.run(command, cwd=ROOT, stdout=log,
                                stderr=subprocess.STDOUT)
    report = {"source": args.source, "table": args.table,
              "source_ir": "pass" if result.returncode == 0 else "fail",
              "callbacks": [], "unresolved": {}, "external_callbacks": []}
    if result.returncode:
        report["first_stop"] = "source_ir"
    else:
        ir = (out / "source/source.ll").read_text()
        table = re.search(r"^@" + re.escape(args.table) + r"\s*=.*$", ir, re.M)
        if not table:
            report["first_stop"] = "table_elided"
        else:
            names = set(re.findall(r"@([A-Za-z_][A-Za-z0-9_]*)\b",
                                   table.group(0).split("=", 1)[1]))
            defined = set(re.findall(r"^define\s+.*?@([A-Za-z_][A-Za-z0-9_]*)\(",
                                     ir, re.M))
            callbacks = sorted(names & defined)
            report["callbacks"] = callbacks
            report["external_callbacks"] = sorted(names - defined)
            for callback in callbacks:
                closure = out / (callback + ".bc")
                subprocess.run(["llvm-extract", "--func=" + callback,
                                "--recursive", str(out / "source/source.ll"),
                                "-o", str(closure)], check=True)
                undefined = subprocess.check_output(
                    ["llvm-nm", "-u", str(closure)], text=True)
                report["unresolved"][callback] = sorted(
                    {line.split()[-1] for line in undefined.splitlines()
                     if line.split()})
            native = {name for symbols in report["unresolved"].values()
                      for name in symbols if not name.startswith(
                          ("bpf_ebpfos_effect_", "bpf_arena_", "llvm."))
                      and name != "bpf_throw"}
            report["first_stop"] = ("unmapped_method_imports" if native else
                                    "external_callbacks" if report["external_callbacks"]
                                    else "no_frame_adapter")
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report["first_stop"])


if __name__ == "__main__":
    main()
