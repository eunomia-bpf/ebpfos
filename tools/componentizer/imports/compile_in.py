#!/usr/bin/env python3
"""Resolve P object imports to C definitions in the exact x86 Kbuild tree.

The index uses leaf objects with saved compile commands. A link or module
aggregate is never mistaken for the C translation unit that owns a symbol.
"""
import argparse
import collections
import csv
import pathlib
import shlex
import subprocess


def compile_commands(build):
    commands = {}
    for saved in build.rglob(".*.o.cmd"):
        rel = saved.relative_to(build)
        obj = saved.parent / rel.name[1:].removesuffix(".cmd")
        if not obj.is_file():
            continue
        first = saved.read_text(errors="replace").splitlines()[0]
        if ":=" not in first:
            continue
        words = shlex.split(first.split(":=", 1)[1].split(" ; ", 1)[0])
        source = next((word for word in reversed(words) if word.endswith(".c")), None)
        if "-c" in words and source:
            commands[obj] = (source, words)
    return commands


def symbol_index(commands, imports):
    files = sorted(commands)
    definitions = collections.defaultdict(set)
    for start in range(0, len(files), 128):
        result = subprocess.run(["llvm-nm", "-A", "--defined-only",
                                 *map(str, files[start:start + 128])],
                                text=True, capture_output=True, check=True)
        for line in result.stdout.splitlines():
            path, separator, remainder = line.partition(": ")
            if not separator:
                continue
            fields = remainder.split()
            if len(fields) < 3 or fields[-1] not in imports:
                continue
            if fields[-2] not in {"T", "W"}:
                continue
            definitions[fields[-1]].add(pathlib.Path(path))
    return definitions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=pathlib.Path, required=True)
    parser.add_argument("--bindings", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with args.bindings.open() as stream:
        imports = {row["import"] for row in csv.DictReader(stream, delimiter="\t")}
    commands = compile_commands(args.build.resolve())
    definitions = symbol_index(commands, imports)
    with (args.out / "providers.tsv").open("w") as stream:
        stream.write("import\tresolution\tsource\tobject\n")
        for name in sorted(imports):
            matches = definitions[name]
            if len(matches) == 1:
                obj = next(iter(matches))
                source = commands[obj][0]
                status = "same_build_c"
            elif matches:
                obj, source, status = "", "", "ambiguous_definition"
            else:
                obj, source, status = "", "", "no_same_build_c"
            stream.write(f"{name}\t{status}\t{source}\t{obj}\n")
    counts = collections.Counter("same_build_c" if len(definitions[name]) == 1
                                 else "ambiguous_definition" if definitions[name]
                                 else "no_same_build_c" for name in imports)
    print(f"leaf C objects={len(commands)} imports={len(imports)} "
          + " ".join(f"{key}={value}" for key, value in sorted(counts.items())))


if __name__ == "__main__":
    main()
