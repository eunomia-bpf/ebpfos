#!/usr/bin/env python3
"""Orchestrate Clang AST extraction; semantics are read by the C++ tool."""
import argparse
import csv
import pathlib
import subprocess


ROOT = pathlib.Path(__file__).resolve().parents[2]


def ast_command(build, unit, name):
    source = {"eventfd": "fs/eventfd.c", "pipe": "fs/pipe.c",
              "brd": "drivers/block/brd.c", "dummy": "drivers/net/dummy.c"}[unit]
    command = ["clang-19", "-fsyntax-only", "-nostdinc", "-D__KERNEL__",
               "-std=gnu11", "-fms-extensions", "-DWARN_CONTEXT_ANALYSIS",
               "-fexperimental-late-parse-attributes"]
    if unit in ("brd", "dummy"):
        command += ["-DMODULE", f'-DKBUILD_MODNAME="{unit}"']
    if unit == "brd":
        command += ["-DCONFIG_BLK_DEV_RAM_COUNT=1",
                    "-DCONFIG_BLK_DEV_RAM_SIZE=32768"]
    for path in (ROOT / "kernel/arch/x86/include",
                 build / "arch/x86/include/generated", ROOT / "kernel/include",
                 build / "include", ROOT / "kernel/arch/x86/include/uapi",
                 build / "arch/x86/include/generated/uapi",
                 ROOT / "kernel/include/uapi", build / "include/generated/uapi"):
        command += ["-I", str(path)]
    command += ["-include", str(ROOT / "kernel/include/linux/compiler-version.h"),
                "-include", str(ROOT / "kernel/include/linux/kconfig.h"),
                "-Xclang", "-ast-dump=json", "-Xclang", "-ast-dump-filter=" + name,
                str(ROOT / "kernel" / source)]
    return command


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--inventory", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--build", type=pathlib.Path, default=ROOT / ".build/kernel-x86_64")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with args.inventory.open() as file:
        rows = list(csv.DictReader(file, delimiter="\t"))
    representative = {}
    for row in rows:
        representative.setdefault(row["import"], row["unit"])
    units = ("eventfd", "pipe", "brd", "dummy")
    asts = []
    with (out / "clang-results.tsv").open("w") as summary:
        summary.write("unit\tfilter\texit\tbytes\n")
        queries = [(unit, "__free_") for unit in units]
        queries += [(unit, name) for name, unit in sorted(representative.items())]
        for index, (unit, name) in enumerate(queries):
            ast = out / f"{index:03d}.json"
            log = out / f"{index:03d}.log"
            command = ast_command(args.build.resolve(), unit, name)
            with ast.open("w") as output, log.open("w") as errors:
                result = subprocess.run(command, stdout=output, stderr=errors)
            size = ast.stat().st_size
            summary.write(f"{unit}\t{name}\t{result.returncode}\t{size}\n")
            if result.returncode or size > 16 * 1024 * 1024:
                ast.unlink()
            elif size:
                asts.append(str(ast))
    build = out / "semantics"
    subprocess.run(["sh", str(ROOT / "tools/componentizer/imports/build-semantics.sh"),
                    str(build)], check=True)
    with (out / "semantics.tsv").open("w") as output:
        subprocess.run([str(build), str(args.inventory.resolve()), *asts],
                       stdout=output, check=True)
    print(out / "semantics.tsv")


if __name__ == "__main__":
    main()
