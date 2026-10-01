#!/usr/bin/env python3
"""Compile an unchanged kernel translation unit with the BPF arch scaffold."""
import argparse
import os
import pathlib
import re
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
    parser.add_argument("--kbuild-build", type=pathlib.Path,
                        help="reuse the source object's saved Kbuild identity and config")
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
    values = {}
    if args.kbuild_build:
        build = args.kbuild_build.resolve()
        relative = pathlib.Path(args.source)
        saved = build / relative.parent / ("." + relative.stem + ".o.cmd")
        if not saved.exists():
            parser.error(f"no saved Kbuild command for {args.source}: {saved}")
        saved_command = saved.read_text().split(":=", 1)[1].split("\n", 1)[0]
        identity = [flag for flag in shlex.split(saved_command)
                    if flag == "-DMODULE" or flag.startswith(
                        ("-DKBUILD_", "-D__KBUILD_MODNAME"))]
        if not any(flag.startswith("-DKBUILD_MODNAME=") for flag in identity):
            parser.error(f"saved Kbuild command lacks identity: {saved}")
        command[command.index("-MD"):command.index("-MD")] = identity
        values = dict(re.findall(r"^#define (CONFIG_[A-Z0-9_]+) (.+)$",
                                 (build / "include/generated/autoconf.h").read_text(),
                                 re.M))
        (out / "kbuild-metadata.txt").write_text(
            str(saved) + "\n" + "\n".join(identity) + "\n")
    elif args.module_name:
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
    for attempt in range(5):
        with (out / f"compile-attempt-{attempt}.log").open("w") as log:
            result = subprocess.run(command, stdout=log,
                                    stderr=subprocess.STDOUT, env=env)
        message = (out / f"compile-attempt-{attempt}.log").read_text()
        if result.returncode == 0 or not values:
            break
        missing = set(re.findall(
            r"error: use of undeclared identifier '(CONFIG_[A-Z0-9_]+)'",
            message)) & values.keys()
        missing -= set(re.findall(r"#define (CONFIG_[A-Z0-9_]+)", config.read_text()))
        if not missing:
            break
        with config.open("a") as file:
            for name in sorted(missing):
                file.write(f"#define {name} {values[name]}\n")
    (out / "compile.log").write_text(message)
    print(f"compile_exit={result.returncode} source={args.source} out={out}")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
