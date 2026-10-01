#!/usr/bin/env python3
"""Inventory unresolved imports in P's successfully generated x86 IR objects."""
import argparse
import csv
import gzip
import pathlib
import re
import subprocess


def paired_name(name, imports):
    """Find reciprocal spelling evidence, which does not prove lifetime semantics."""
    options = []
    for old, new in (("unlock", "lock"), ("lock", "unlock"),
                     ("down_", "up_"), ("up_", "down_"),
                     ("get", "put"), ("put", "get")):
        if old in name:
            options.append(name.replace(old, new, 1))
    if "lock_interruptible" in name:
        options.append(name.replace("lock_interruptible", "unlock", 1))
    if name.endswith("irqsave"):
        options.append(name[:-7] + "irqrestore")
    return next((option for option in options if option in imports), "")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("objects", type=pathlib.Path)
    parser.add_argument("vmlinux", type=pathlib.Path)
    parser.add_argument("output", type=pathlib.Path)
    parser.add_argument("--live-ir", action="store_true",
                        help="count IR references after omitting module asm metadata")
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
        if args.live_ir:
            ir = obj.with_name("lowered.ll")
            if ir.exists():
                source_text = ir.read_text()
            else:
                with gzip.open(str(ir) + ".gz", "rt") as stream:
                    source_text = stream.read()
            provided = set(re.findall(r'^declare [^\n]*@([^\s(]+)\([^\n]*section "\.ksyms"',
                                      source_text, re.MULTILINE))
            inventory = "\n".join(line for line in source_text.splitlines()
                                  if not line.startswith("module asm ")) + "\n"
            bitcode = args.output / (obj.parent.name + ".bc")
            subprocess.run(["llvm-as", "-o", str(bitcode)], input=inventory,
                           text=True, check=True)
            symbols = subprocess.run(["llvm-nm", "-u", str(bitcode)],
                                     text=True, capture_output=True, check=True)
            bitcode.unlink()
            imports = args.output / (obj.parent.name + ".imports")
            imports.write_text("\n".join(name for name in
                                         (line.split()[-1] for line in symbols.stdout.splitlines())
                                         if name not in provided) + "\n")
            command.extend([obj.parent.name, str(imports)])
        else:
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
    sleep_path = args.output / "sleep.tsv"
    sleeper = args.output / "sleep"
    subprocess.run(["sh", str(root / "tools/componentizer/imports/build-sleep.sh"),
                    str(sleeper)], check=True)
    with sleep_path.open("w") as output:
        with subprocess.Popen(["llvm-objdump", "-d", "--no-show-raw-insn",
                               str(args.vmlinux)], stdout=subprocess.PIPE) as disassembly:
            subprocess.run([str(sleeper), str(args.output / "bindings.tsv")],
                           stdin=disassembly.stdout, stdout=output, check=True)
            disassembly.stdout.close()
            if disassembly.wait():
                raise RuntimeError("vmlinux disassembly failed")
    with sleep_path.open() as stream:
        sleep = {row["import"]: row for row in
                 csv.DictReader(stream, delimiter="\t")}
    by_name = {row["import"]: row["status"] for row in rows}
    with (args.output / "classes.tsv").open("w") as stream:
        stream.write("import\tclass\tbtf_status\tpair\tsleepable\tbinding\n")
        for name in sorted(names):
            pair = paired_name(name, names)
            if pair and any(part in name for part in ("lock", "unlock", "down_", "up_")):
                kind = "lock_pair"
            elif pair and any(part in name for part in ("get", "put")):
                kind = "get_put_spelling_only"
            else:
                kind = "ordinary_import"
            evidence = sleep.get(name, {})
            # Unknown call edges are sleepable, as are missing graph entries.
            sleeping = (not evidence or evidence["reachable_sleep"] == "1" or
                        evidence["unknown_edge"] == "1")
            binding = "bound" if name == "fput" else "unbound"
            stream.write(f"{name}\t{kind}\t{by_name[name]}\t{pair}\t"
                         f"{int(sleeping)}\t{binding}\n")
    print(f"{len(objects)} objects, {len(rows)} occurrences, {len(names)} imports")
    print((args.output / "counts.tsv").read_text(), end="")


if __name__ == "__main__":
    main()
