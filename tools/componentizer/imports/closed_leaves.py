#!/usr/bin/env python3
"""Find self-contained same-build C callees beyond a component's source cut."""
import argparse
import collections
import csv
import os
import pathlib
import re
import subprocess

from compile_in import compile_commands, compile_ir, linked_objects, symbol_index
from trial import module_assembly, run, writable_definitions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=pathlib.Path, required=True)
    parser.add_argument("--frontier", type=pathlib.Path, required=True,
                        help="prior trial's components directory")
    parser.add_argument("--plugin", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args()
    build, out = args.build.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    names = set()
    for path in args.frontier.rglob("donor-edges.tsv"):
        with path.open() as stream:
            names.update(row["import"] for row in csv.DictReader(stream, delimiter="\t"))
    commands = compile_commands(build)
    definitions = symbol_index(commands, names, linked_objects(build))
    roots = collections.defaultdict(set)
    for name in names:
        if len(definitions[name]) == 1:
            roots[next(iter(definitions[name]))].add(name)
    with (out / "closed-leaves.tsv").open("w") as stream:
        stream.write("import\tobject\tir\tstatus\n")
        for obj, selected in sorted(roots.items()):
            _, _, ir, status = compile_ir(build, out, obj, *commands[obj])
            for name in sorted(selected):
                candidate = out / "slices" / obj.relative_to(build).with_suffix("") / (name + ".ll")
                candidate.parent.mkdir(parents=True, exist_ok=True)
                if status == "compiled":
                    command = ["opt", "-load-pass-plugin=" + str(args.plugin.resolve()),
                               "-passes=u-provider-closure,globaldce,u-global-subprograms,verify",
                               "-S", str(ir), "-o", str(candidate)]
                    ok = run(command, candidate.with_suffix(".log"),
                             {**os.environ, "U_PROVIDER_ROOTS": name})
                    status_one = "slice_failed" if not ok else ""
                else:
                    status_one = "clang_failed"
                if not status_one:
                    text = candidate.read_text()
                    bitcode = candidate.with_suffix(".bc")
                    assembled = subprocess.run(["llvm-as", str(candidate), "-o", str(bitcode)],
                                               text=True, capture_output=True)
                    scan = (subprocess.run(["llvm-nm", "-u", str(bitcode)],
                                           text=True, capture_output=True)
                            if assembled.returncode == 0 else assembled)
                    if scan.returncode or scan.stdout.strip():
                        status_one = "external_reference"
                    elif re.search(r'\b(?:call|invoke|callbr)\b[^@\n]*\s%[-\w.]+\(', text):
                        status_one = "indirect_call"
                    elif writable_definitions(text):
                        status_one = "writable_state"
                    elif module_assembly(text) or " asm " in text or "@llvm.x86." in text:
                        status_one = "machine_operation"
                    else:
                        status_one = "closed_c"
                stream.write(f"{name}\t{obj}\t{ir if status_one == 'closed_c' else ''}"
                             f"\t{status_one}\n")
    print(f"candidates={len(names)} " + " ".join(
        f"{name}={count}" for name, count in sorted(collections.Counter(
            row["status"] for row in csv.DictReader(
                (out / "closed-leaves.tsv").open(), delimiter="\t")).items())))


if __name__ == "__main__":
    main()
