#!/usr/bin/env python3
"""Try unchanged network driver C with Z's BPF arch port (front-end diagnostic)."""
import argparse
import os
import pathlib
import shlex
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("driver", choices=("dummy", "veth"))
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--object", action="store_true")
    parser.add_argument("--abi-plugin", type=pathlib.Path)
    parser.add_argument("--opt", choices=("0", "1", "2"), default="2")
    args = parser.parse_args()

    root = pathlib.Path(__file__).resolve().parents[3]
    kernel = pathlib.Path(os.environ.get("M2_KERNEL_SOURCE", root / "kernel")).resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    arch = out / "arch"
    # Z's front end creates the asm-generic overlay and target-generated headers.
    scaffold = ["python3", str(root / "tools/componentizer/arch/ebpf/compile.py"),
                "--source", str(kernel), "--unit", "eventfd",
                "--out", str(arch)]
    if args.object:
        scaffold.append("--object")
    with (out / "arch-scaffold.log").open("w") as log:
        subprocess.run(scaffold, stdout=log, stderr=subprocess.STDOUT)

    config = arch / "overlay/generated/autoconf.h"
    with config.open("a") as file:
        file.write("#define CONFIG_NET 1\n#define CONFIG_INET 1\n"
                   "#define CONFIG_NETDEVICES 1\n"
                   f"#define CONFIG_{args.driver.upper()} 1\n")
        if args.driver == "veth":
            file.write("#define CONFIG_PAGE_POOL 1\n")

    kind = "object" if args.object else "ir"
    command = shlex.split((arch / (kind + "-command.txt")).read_text())
    command[command.index("-O2")] = "-O" + args.opt
    command[command.index("-D__KERNEL__") + 1:command.index("-D__KERNEL__") + 1] = [
        "-DMODULE", f'-DKBUILD_MODNAME="{args.driver}"']
    if args.driver == "veth":
        # page-pool uses zero when PAGE_OFFSET has no compile-time address.
        command.insert(command.index("-DMODULE"), "-DPAGE_OFFSET=0UL")
    if args.abi_plugin:
        command[command.index("-MD"):command.index("-MD")] = [
            "-include", str(root / "experiments/modules/net/arena-runtime.h"),
            "-fpass-plugin=" + str(args.abi_plugin.resolve())]
    command[command.index("-MF") + 1] = str(out / (args.driver + ".d"))
    command[-3] = str(kernel / "drivers/net" / (args.driver + ".c"))
    command[-1] = str(out / (args.driver + (".o" if args.object else ".ll")))
    (out / "command.txt").write_text(shlex.join(command) + "\n")
    env = None
    if args.abi_plugin:
        env = dict(os.environ, EBPFOS_ARENA_ABI="1")
    with (out / "compile.log").open("w") as log:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT,
                                env=env)
    print(f"{args.driver} {kind} compile_exit={result.returncode} out={out}")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
