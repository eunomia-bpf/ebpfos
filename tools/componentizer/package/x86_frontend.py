#!/usr/bin/env python3
"""Reuse P's normal x86 Kbuild IR compiler for ops package inputs."""

import argparse
import os
from pathlib import Path
import shlex
import subprocess

ROOT = Path(__file__).resolve().parents[3]


def build_plugin(output):
    flags = subprocess.check_output(
        ["llvm-config", "--cxxflags", "--ldflags", "--libs", "core", "passes"],
        text=True).split()
    subprocess.run(["clang++", "-fPIC", "-shared",
                    str(ROOT / "tools/componentizer/plan/x86_ir_pass.cpp"),
                    "-o", str(output), *flags, "-Wl,-z,defs"], check=True)


def source_ir(source, build, out, plugin, extra_cflags=()):
    path = out / "sources" / source.removesuffix(".c") / "source.ll"
    path.parent.mkdir(parents=True, exist_ok=True)
    src = Path(source)
    saved = build / src.parent / ("." + src.stem + ".o.cmd")
    if not saved.exists():
        (path.parent / "compile.log").write_text("missing Kbuild saved command\n")
        return None
    line = saved.read_text().splitlines()[0].split(" ; ", 1)[0]
    command = shlex.split(line.split(":=", 1)[1])
    compiler = Path(command[0]).name
    if not compiler.startswith("clang"):
        (path.parent / "compile.log").write_text(
            f"saved Kbuild compiler is {compiler}; x86 IR requires a Clang Kbuild\n")
        return None
    command = [arg for arg in command
               if not arg.startswith(("-Wp,-MMD", "-fpass-plugin="))]
    command[1:1] = extra_cflags
    command.remove("-c")
    command += ["-S", "-emit-llvm"]
    command[command.index("-o") + 1] = str(path.resolve())
    (path.parent / "command.txt").write_text(shlex.join(command) + "\n")
    with (path.parent / "compile.log").open("w") as log:
        compiled = subprocess.run(command, cwd=build, stdout=log,
                                  stderr=subprocess.STDOUT)
    if compiled.returncode:
        return None
    with (path.parent / "inventory.log").open("w") as log:
        scanned = subprocess.run(["opt", "-load-pass-plugin=" + str(plugin),
                                  "-passes=p-x86-inventory", "-disable-output",
                                  str(path)], stdout=log, stderr=subprocess.STDOUT,
                                 env={**os.environ, "P_X86_RECORD": str(
                                     (path.parent / "forms.tsv").resolve())})
    return path if scanned.returncode == 0 else None


def lower_closure(source, target, out, plugin, import_plugin, bound_pairs):
    """Retarget one P entry closure, then apply U's admitted import bindings."""
    out.mkdir(parents=True, exist_ok=True)
    lowered = out / "lowered.ll"
    env = dict(os.environ, P_X86_ROOTS=target,
               P_X86_TABLE=str(ROOT / "experiments/p-planner/x86-asm-table-round7.tsv"))
    command = ["opt", "-load-pass-plugin=" + str(plugin),
               "-passes=p-x86-closure,globaldce,p-x86-lower,"
               "p-x86-aggregate-imports,globaldce,verify", "-S", str(source),
               "-o", str(lowered)]
    with (out / "lower.log").open("w") as log:
        subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT,
                       check=True)
    if "P_X86_ROOTS matched=0" in (out / "lower.log").read_text():
        raise ValueError(f"no x86 IR definition for {target}")
    bound = out / "bound.ll"
    command = ["opt", "-load-pass-plugin=" + str(import_plugin),
               "-passes=u-bound-imports,verify", "-S", str(lowered),
               "-o", str(bound)]
    with (out / "bound.log").open("w") as log:
        subprocess.run(command, env={**os.environ, "U_BOUND_PAIRS": str(bound_pairs)},
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    return bound


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--plugin", type=Path)
    parser.add_argument("--extra-cflag", action="append", default=[])
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    plugin = args.plugin or args.out / "x86-ir-pass.so"
    if not plugin.exists():
        build_plugin(plugin)
    path = source_ir(args.source, args.build.resolve(), args.out.resolve(),
                     plugin.resolve(), args.extra_cflag)
    if path is None:
        print("X86_IR_FAIL", args.source)
        return 1
    print("X86_IR_PASS", args.source, path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
