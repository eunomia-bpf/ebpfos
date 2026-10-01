#!/usr/bin/env python3
"""Classify unresolved IR symbols at a transitive compile-in frontier."""
import argparse
import collections
import csv
import pathlib
import shlex
import subprocess

from compile_in import linked_objects


def object_sources(build):
    sources = {}
    for saved in build.rglob(".*.o.cmd"):
        obj = saved.parent / saved.name[1:].removesuffix(".cmd")
        if not obj.is_file():
            continue
        first = saved.read_text(errors="replace").splitlines()[0]
        if ":=" not in first:
            continue
        words = shlex.split(first.split(":=", 1)[1].split(" ; ", 1)[0])
        if "-c" not in words:
            continue
        source = next((word for word in reversed(words)
                       if word.endswith((".c", ".S", ".s"))), None)
        if source:
            sources[obj] = source
    return sources


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=pathlib.Path, required=True)
    parser.add_argument("--bindings", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args()
    with args.bindings.open() as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    names = {row["import"] for row in rows}
    sources = object_sources(args.build.resolve())
    definitions = collections.defaultdict(set)
    members = linked_objects(args.build.resolve())
    objects = sorted(obj for obj in sources if members is None or obj in members)
    for start in range(0, len(objects), 128):
        result = subprocess.run(["llvm-nm", "-A", "--defined-only",
                                 *map(str, objects[start:start + 128])],
                                text=True, capture_output=True, check=True)
        for line in result.stdout.splitlines():
            obj, separator, rest = line.partition(": ")
            fields = rest.split()
            if separator and len(fields) >= 3 and fields[-1] in names:
                definitions[fields[-1]].add((sources[pathlib.Path(obj)], fields[-2]))
    args.out.mkdir(parents=True, exist_ok=True)
    classes = {}
    with (args.out / "frontier-classes.tsv").open("w") as stream:
        stream.write("import\tclass\tsources\n")
        for name in sorted(names):
            found = definitions[name]
            kinds = {"assembly" if source.endswith((".S", ".s")) else
                     "C_function" if kind in "TtWw" else "C_state"
                     for source, kind in found}
            if name.startswith("llvm."):
                status = "compiler_intrinsic"
            elif name.startswith(("__SCT__", "__ebpfos_", "bpf_ebpfos_effect_")):
                status = "generated_operation"
            elif not found:
                status = "no_same_build_definition"
            elif len(kinds) == 1:
                status = next(iter(kinds))
            else:
                status = "mixed_definitions"
            classes[name] = status
            stream.write(f"{name}\t{status}\t{','.join(sorted(source for source, _ in found))}\n")
    occurrences = collections.Counter(classes[row["import"]] for row in rows)
    distinct = collections.Counter(classes.values())
    with (args.out / "counts.tsv").open("w") as stream:
        stream.write("class\toccurrences\tdistinct\n")
        for name in sorted(distinct):
            stream.write(f"{name}\t{occurrences[name]}\t{distinct[name]}\n")
    print((args.out / "counts.tsv").read_text(), end="")


if __name__ == "__main__":
    main()
