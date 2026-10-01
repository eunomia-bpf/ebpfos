#!/usr/bin/env python3
"""Build a Clang compilation database from Kbuild .cmd files and scan field uses.

Usage: run.py --build .build/NAME --out results/e2-NAME [--source fs/pipe.c ...]
The chosen build must have CONFIG_SHMEM=y for the tmpfs result.
"""
import argparse
import csv
import json
import pathlib
import shlex
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
KERNEL = ROOT / "kernel"
DEFAULT = ("fs/pipe.c", "fs/splice.c", "mm/shmem.c", "mm/filemap.c",
           "fs/open.c", "fs/file_table.c", "fs/read_write.c", "io_uring/splice.c")


def command(build, source, commands_from):
    obj = pathlib.Path(source).with_suffix(".o")
    cmdfile = commands_from / obj.parent / ("." + obj.name + ".cmd")
    line = cmdfile.read_text().splitlines()[0].split(":=", 1)[1].split(" ; ", 1)[0]
    args = shlex.split(line)
    kept = []
    skip = False
    for arg in args[1:]:
        if skip:
            skip = False
            continue
        if arg in ("-o", "-c"):
            skip = arg == "-o"
            continue
        if arg.startswith("-Wp,-MMD,") or arg.startswith("-MMD"):
            continue
        if arg == str(KERNEL / source):
            continue
        kept.append(arg)
    return kept


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build", type=pathlib.Path, required=True)
    p.add_argument("--commands-from", type=pathlib.Path,
                   help="Kbuild .cmd directory if the selected config has no compiled objects")
    p.add_argument("--clang-include", type=pathlib.Path,
                   default=pathlib.Path("/usr/lib/llvm-18/include"))
    p.add_argument("--out", type=pathlib.Path, required=True)
    p.add_argument("--source", action="append", choices=DEFAULT)
    p.add_argument("--define", action="append", default=[], help="extra Kconfig macro, e.g. CONFIG_TMPFS=1")
    a = p.parse_args()
    build, out = a.build.resolve(), a.out.resolve()
    commands_from = (a.commands_from or a.build).resolve()
    out.mkdir(parents=True, exist_ok=True)
    scanner = out / "scan"
    subprocess.run(["clang++", "-std=c++17", "-O2", "tools/ownership/scan.cc",
                    "-I" + str(a.clang_include.resolve()), "-L/usr/lib/llvm-18/lib",
                    "-Wl,-rpath,/usr/lib/llvm-18/lib", "/usr/lib/llvm-18/lib/libclang.so.1",
                    "-o", str(scanner)],
                   cwd=ROOT, check=True)
    sources = a.source or DEFAULT
    db = []
    rows = set()
    calls = set()
    with (out / "diagnostics.log").open("w") as log:
        for source in sources:
            try:
                args = command(build, source, commands_from)
            except FileNotFoundError:
                log.write(f"MISSING KBUILD COMMAND: {source}\n")
                continue
            args.extend(["-D" + value for value in a.define])
            args.extend(["-I" + str(commands_from / "arch/x86/include/generated"),
                         "-I" + str(commands_from / "arch/x86/include/generated/uapi"),
                         "-I" + str(commands_from / "include")])
            db.append({"directory": str(build), "file": str(KERNEL / source),
                       "arguments": ["clang", *args, "-c", str(KERNEL / source)]})
            proc = subprocess.run([str(scanner), str(KERNEL / source), *args],
                                  cwd=build, text=True, capture_output=True)
            log.write(f"{source}: exit={proc.returncode}\n{proc.stderr}\n")
            if proc.returncode:
                continue
            for line in proc.stdout.splitlines():
                fields = line.split("\t")
                if len(fields) == 5 and fields[0] == "CALL":
                    calls.add(tuple(fields[1:]))
                if len(fields) == 8:
                    rows.add(tuple(fields))
    (out / "compile_commands.json").write_text(json.dumps(db, indent=2) + "\n")
    with (out / "accesses.tsv").open("w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(("struct", "field", "mode", "function", "function_file",
                    "line", "access_file", "pointer_path"))
        w.writerows(sorted(rows))
    with (out / "calls.tsv").open("w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(("caller", "callee", "file", "line"))
        w.writerows(sorted(calls))
    print(f"{len(db)} translation units, {len(rows)} unique field uses; {out}")
    return 0 if len(db) == len(sources) else 1


if __name__ == "__main__":
    sys.exit(main())
