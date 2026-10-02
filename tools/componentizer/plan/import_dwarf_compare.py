#!/usr/bin/env python3
"""Compare consumer and provider C prototypes in same-build object DWARF."""

import argparse
import csv
from functools import cache
from pathlib import Path
import re
import subprocess


DIE = re.compile(r"^0x[0-9a-f]+:( +)(DW_TAG_\w+)")
TYPE = re.compile(r'DW_AT_type\s+\([^\n]*?"([^"]+)"\)')
NAME = re.compile(r'DW_AT_name\s+\("([^"]+)"\)')


@cache
def prototypes(obj, symbol, dwarfdump, require_definition=False):
    output = subprocess.run([dwarfdump, "--show-children", "--name", symbol, str(obj)],
                            check=True, capture_output=True, text=True).stdout
    entries = []
    entry = None
    parameter = None
    root_attributes = False
    for line in output.splitlines():
        match = DIE.match(line)
        if match:
            depth, kind = len(match[1]), match[2]
            if depth == 1:
                if entry:
                    entries.append(entry)
                entry = {"name": None, "return": "void", "args": [], "declaration": False} \
                    if kind == "DW_TAG_subprogram" else None
                parameter = None
                root_attributes = True
            elif entry and depth == 3 and kind == "DW_TAG_formal_parameter":
                parameter = {"type": None}
                entry["args"].append(parameter)
                root_attributes = False
            else:
                parameter = None
                root_attributes = False
            continue
        if not entry:
            continue
        typ = TYPE.search(line)
        if typ:
            if root_attributes:
                entry["return"] = typ[1]
            elif parameter is not None:
                parameter["type"] = typ[1]
        if root_attributes:
            name = NAME.search(line)
            if name:
                entry["name"] = name[1]
            if "DW_AT_declaration" in line and "(true)" in line:
                entry["declaration"] = True
    if entry:
        entries.append(entry)
    result = set()
    for entry in entries:
        if entry["name"] != symbol or any(arg["type"] is None for arg in entry["args"]):
            continue
        result.add((entry["declaration"], entry["return"],
                    tuple(arg["type"] for arg in entry["args"])))
    definitions = {(ret, args) for declaration, ret, args in result if not declaration}
    declarations = {(ret, args) for declaration, ret, args in result if declaration}
    return definitions if require_definition else definitions or declarations


def render(proto):
    ret, args = proto
    return f"{ret} ({', '.join(args)})"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--imports", type=Path, required=True)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--dwarfdump", default="llvm-dwarfdump")
    args = parser.parse_args()
    with args.imports.open(newline="") as stream:
        imports = list(csv.DictReader(stream, delimiter="\t"))
    groups = {}
    for row in imports:
        key = (row["consumer"], row["provider"], row["callee"])
        groups.setdefault(key, []).append(row)
    args.out.mkdir(parents=True, exist_ok=True)
    fields = ("consumer", "provider", "callee", "sites", "consumer_c", "provider_c",
              "btf_abi_status", "status")
    with (args.out / "import-dwarf-checks.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        counts = {}
        for (consumer, provider, callee), rows in sorted(groups.items()):
            consumer_types = prototypes(args.build / (consumer.removesuffix(".c") + ".o"),
                                        callee, args.dwarfdump)
            provider_types = prototypes(args.build / (provider.removesuffix(".c") + ".o"),
                                        callee, args.dwarfdump, require_definition=True)
            if len(consumer_types) != 1 or len(provider_types) != 1:
                status = "missing_or_ambiguous_dwarf"
            elif consumer_types != provider_types:
                status = "c_prototype_mismatch"
            else:
                status = "c_prototype_match"
            counts[status] = counts.get(status, 0) + 1
            writer.writerow(dict(consumer=consumer, provider=provider, callee=callee,
                                 sites=len(rows),
                                 consumer_c=" | ".join(map(render, sorted(consumer_types))) or "-",
                                 provider_c=" | ".join(map(render, sorted(provider_types))) or "-",
                                 btf_abi_status=",".join(sorted({row["status"] for row in rows})),
                                 status=status))
    summary = [f"pairs\t{len(groups)}", f"sites\t{len(imports)}"]
    summary += [f"{status}\t{count}" for status, count in sorted(counts.items())]
    (args.out / "counts.tsv").write_text("\n".join(summary) + "\n")
    print("\n".join(summary))


if __name__ == "__main__":
    main()
