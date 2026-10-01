#!/usr/bin/env python3
"""Reuse P's normal x86 Kbuild IR compiler for ops package inputs."""

import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/componentizer/plan"))
from x86_ir_round import compile_unit  # noqa: E402


def build_plugin(output):
    flags = subprocess.check_output(
        ["llvm-config", "--cxxflags", "--ldflags", "--libs", "core", "passes"],
        text=True).split()
    subprocess.run(["clang++", "-fPIC", "-shared",
                    str(ROOT / "tools/componentizer/plan/x86_ir_pass.cpp"),
                    "-o", str(output), *flags, "-Wl,-z,defs"], check=True)


def source_ir(source, build, out, plugin):
    compiled, scanned = compile_unit(source, build, out, plugin)[1:]
    path = out / "sources" / source.removesuffix(".c") / "source.ll"
    return path if compiled == "pass" and scanned == "pass" else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--plugin", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    plugin = args.plugin or args.out / "x86-ir-pass.so"
    if not plugin.exists():
        build_plugin(plugin)
    path = source_ir(args.source, args.build.resolve(), args.out.resolve(), plugin.resolve())
    if path is None:
        print("X86_IR_FAIL", args.source)
        return 1
    print("X86_IR_PASS", args.source, path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
