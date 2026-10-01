#!/usr/bin/env python3
"""Compile an unchanged kernel translation unit with the BPF arch scaffold."""
import argparse
import os
import pathlib
import shlex
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", help="path relative to the kernel tree")
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--config", action="append", default=[],
                        help="additional CONFIG_* name, without CONFIG_ prefix")
    parser.add_argument("--object", action="store_true")
    parser.add_argument("--opt", choices=("0", "1", "2"), default="2")
    parser.add_argument("--module-name", help="Kbuild module name for a modular translation unit")
    parser.add_argument("--plugin", type=pathlib.Path, action="append", default=[])
    parser.add_argument("--arena-abi", type=pathlib.Path,
                        help="generic arena ABI pass shared with module lanes")
    args = parser.parse_args()
    root = pathlib.Path(__file__).resolve().parents[4]
    source = root / "kernel" / args.source
    if not source.is_file() or source.suffix != ".c":
        parser.error("source must be a C file inside kernel")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    scaffold = ["python3", str(root / "tools/componentizer/arch/ebpf/compile.py"),
                "--source", str(root / "kernel"), "--unit", "eventfd",
                "--out", str(out / "arch")]
    with (out / "scaffold.log").open("w") as log:
        subprocess.run(scaffold, stdout=log, stderr=subprocess.STDOUT,
                       check=True)
    config = out / "arch/overlay/generated/autoconf.h"
    with config.open("a") as file:
        for name in args.config:
            if not name.isidentifier() or name.startswith("CONFIG_"):
                parser.error("--config must be a bare C identifier")
            file.write(f"#define CONFIG_{name} 1\n")
    command = shlex.split((out / "arch/ir-command.txt").read_text())
    command[command.index("-O2")] = "-O" + args.opt
    if args.module_name:
        if not args.module_name.isidentifier():
            parser.error("--module-name must be a C identifier")
        command[command.index("-MD"):command.index("-MD")] = [
            "-DMODULE", f'-DKBUILD_MODNAME="{args.module_name}"']
    for plugin in args.plugin:
        command.insert(command.index("-MD"), "-fpass-plugin=" +
                       str(plugin.resolve()))
    if args.arena_abi:
        command[command.index("-MD"):command.index("-MD")] = [
            "-include", str(root / "tools/componentizer/arch/ebpf/arena-runtime.h"),
            "-fpass-plugin=" + str(args.arena_abi.resolve())]
    command[command.index("-MF") + 1] = str(out / "source.d")
    if args.object:
        command.remove("-emit-llvm")
        command[command.index("-S")] = "-c"
    command[-3] = str(source)
    command[-1] = str(out / ("source.o" if args.object else "source.ll"))
    (out / "command.txt").write_text(shlex.join(command) + "\n")
    env = dict(os.environ)
    if args.arena_abi:
        env["EBPFOS_ARENA_ABI"] = "1"
    with (out / "compile.log").open("w") as log:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT,
                                env=env)
    print(f"compile_exit={result.returncode} source={args.source} out={out}")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
