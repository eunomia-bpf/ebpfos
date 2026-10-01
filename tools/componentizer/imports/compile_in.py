#!/usr/bin/env python3
"""Resolve P object imports to C definitions in the exact x86 Kbuild tree.

The index uses leaf objects with saved compile commands. A link or module
aggregate is never mistaken for the C translation unit that owns a symbol.
"""
import argparse
import collections
import concurrent.futures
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


def linked_objects(build):
    """Leaf objects selected by Kbuild for vmlinux and built modules."""
    archive = build / "vmlinux.a"
    order = build / "modules.order"
    if not archive.is_file() and not order.is_file():
        return None
    members = set()
    if archive.is_file():
        listed = subprocess.check_output(["llvm-ar", "t", str(archive)], text=True)
        members.update(pathlib.Path(name).resolve() for name in listed.splitlines())
    if order.is_file():
        for name in order.read_text().splitlines():
            module = build / pathlib.Path(name).with_suffix(".mod")
            if module.is_file():
                members.update((build / obj).resolve()
                               for obj in module.read_text().splitlines())
    return members


def symbol_index(commands, imports=None, members=None):
    files = sorted(obj for obj in commands if members is None or obj in members)
    candidates = collections.defaultdict(lambda: collections.defaultdict(set))
    for start in range(0, len(files), 128):
        result = subprocess.run(["llvm-nm", "-A", "--defined-only",
                                 *map(str, files[start:start + 128])],
                                text=True, capture_output=True, check=True)
        for line in result.stdout.splitlines():
            path, separator, remainder = line.partition(": ")
            if not separator:
                continue
            fields = remainder.split()
            if len(fields) < 3 or (imports is not None and fields[-1] not in imports):
                continue
            if fields[-2] not in {"T", "W"}:
                continue
            candidates[fields[-1]][fields[-2]].add(pathlib.Path(path))
    # The linker selects a strong definition over any weak fallback. Multiple
    # strong (or weak-only) definitions remain ambiguous; never guess an owner.
    definitions = collections.defaultdict(set)
    for name, kinds in candidates.items():
        definitions[name] = kinds["T"] or kinds["W"]
    return definitions


def compile_ir(build, out, obj, source, words):
    target = out / "providers" / obj.relative_to(build)
    target = target.with_suffix(".ll")
    target.parent.mkdir(parents=True, exist_ok=True)
    command = [word for word in words if not word.startswith(("-Wp,-MMD", "-fpass-plugin="))]
    command[0] = "clang"
    command.remove("-c")
    command.extend(["-S", "-emit-llvm"])
    command[command.index("-o") + 1] = str(target)
    with target.with_suffix(".log").open("w") as log:
        result = subprocess.run(command, cwd=build, stdout=log,
                                stderr=subprocess.STDOUT)
    return obj, source, target, "compiled" if result.returncode == 0 else "clang_failed"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=pathlib.Path, required=True)
    parser.add_argument("--bindings", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--compile", action="store_true",
                        help="compile unique C providers to x86 LLVM IR")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with args.bindings.open() as stream:
        imports = {row["import"] for row in csv.DictReader(stream, delimiter="\t")}
    commands = compile_commands(args.build.resolve())
    members = linked_objects(args.build.resolve())
    definitions = symbol_index(commands, imports, members)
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
    print(f"leaf C objects={len(commands)} linked={len(members) if members is not None else 'unknown'} "
          f"imports={len(imports)} "
          + " ".join(f"{key}={value}" for key, value in sorted(counts.items())))
    if args.compile:
        selected = sorted({next(iter(definitions[name])) for name in imports
                           if len(definitions[name]) == 1})
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda obj: compile_ir(args.build.resolve(), args.out.resolve(),
                                                            obj, *commands[obj]), selected))
        with (args.out / "provider-compile.tsv").open("w") as stream:
            stream.write("object\tsource\tir\tstatus\n")
            for row in results:
                stream.write("\t".join(map(str, row)) + "\n")
        print(f"provider units={len(results)} "
              + " ".join(f"{key}={value}" for key, value in
                         sorted(collections.Counter(row[-1] for row in results).items())))


if __name__ == "__main__":
    main()
