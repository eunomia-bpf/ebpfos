#!/usr/bin/env python3
"""Inventory unresolved imports in P's successfully generated x86 IR objects."""
import argparse
import csv
import pathlib
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("objects", type=pathlib.Path)
    parser.add_argument("vmlinux", type=pathlib.Path)
    parser.add_argument("output", type=pathlib.Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    objects = sorted(args.objects.glob("components/**/component.o"))
    if not objects:
        parser.error("no component.o files found")
    root = pathlib.Path(__file__).resolve().parents[2]
    generator = args.output / "generate"
    subprocess.run(["sh", str(root / "tools/componentizer/imports/build.sh"),
                    str(generator)], check=True)
    command = [str(generator), str(args.vmlinux),
               str(args.output / "bindings.tsv"),
               str(args.output / "candidates.c")]
    for obj in objects:
        command.extend([obj.parent.name, str(obj)])
    subprocess.run(command, check=True)
    with (args.output / "bindings.tsv").open() as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    names = {row["import"] for row in rows}
    statuses = {}
    for row in rows:
        statuses.setdefault(row["status"], set()).add(row["import"])
    with (args.output / "counts.tsv").open("w") as stream:
        stream.write("class\toccurrences\tdistinct\n")
        for status in sorted(statuses):
            stream.write(f"{status}\t{sum(row['status'] == status for row in rows)}"
                         f"\t{len(statuses[status])}\n")
        stream.write(f"TOTAL\t{len(rows)}\t{len(names)}\n")
    print(f"{len(objects)} objects, {len(rows)} occurrences, {len(names)} imports")
    print((args.output / "counts.tsv").read_text(), end="")


if __name__ == "__main__":
    main()
