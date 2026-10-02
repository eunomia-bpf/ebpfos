#!/usr/bin/env python3
"""Locate transitive compile-in state roots in the same-build vmlinux BTF."""

import argparse
import collections
import csv
from pathlib import Path
import re
import subprocess


def btf_sections(raw):
    variables = {}
    sections = collections.defaultdict(set)
    current_section = None
    for line in raw.splitlines():
        item = re.match(r"^\[(\d+)\] (.*)$", line)
        if item:
            type_id, kind = int(item[1]), item[2]
            variable = re.match(r"VAR '([^']+)'", kind)
            if variable:
                variables[type_id] = variable[1]
            section = re.match(r"DATASEC '([^']+)'", kind)
            current_section = section[1] if section else None
        elif current_section:
            member = re.search(r"\btype_id=(\d+)\b", line)
            if member:
                sections[int(member[1])].add(current_section)
    names = collections.defaultdict(set)
    for type_id, name in variables.items():
        names[name].update(sections[type_id])
    return names


def elf_sections(vmlinux):
    headers = subprocess.check_output(["llvm-readelf", "-SW", vmlinux], text=True)
    symbols = subprocess.check_output(["llvm-readelf", "-sW", vmlinux], text=True)
    section_names = {}
    for line in headers.splitlines():
        match = re.match(r"\s*\[\s*(\d+)\]\s+(\S+)", line)
        if match:
            section_names[int(match[1])] = match[2]
    names = collections.defaultdict(set)
    for line in symbols.splitlines():
        match = re.match(r"\s*\d+:\s+\S+\s+\d+\s+OBJECT\s+"
                         r"\S+\s+\S+\s+(\d+)\s+(\S+)$", line)
        if match and int(match[1]) in section_names:
            names[match[2]].add(section_names[int(match[1])])
    return names


def classify(name, btf, elf):
    for candidate, evidence in ((name, "exact"),
                                (re.sub(r"\.\d+$", "", name), "llvm_local_suffix")):
        btf_sections = btf.get(candidate, set())
        elf_sections = elf.get(candidate, set())
        if btf_sections or elf_sections:
            if btf_sections and elf_sections and btf_sections != elf_sections:
                return ",".join(sorted(btf_sections | elf_sections)), "btf_elf_conflict"
            origin = "btf_and_elf" if btf_sections and elf_sections else (
                "btf" if btf_sections else "elf")
            return ",".join(sorted(btf_sections | elf_sections)), evidence + "_" + origin
    return "", "absent"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--btf", type=Path, required=True)
    parser.add_argument("--vmlinux", type=Path, required=True)
    parser.add_argument("--trial", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    btf = btf_sections(args.btf.read_text())
    elf = elf_sections(args.vmlinux)
    paths = sorted((args.trial / "components").glob("**/state.tsv"))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w") as stream:
        output = csv.writer(stream, delimiter="\t", lineterminator="\n")
        output.writerow(("unit", "root", "btf_section", "evidence"))
        for path in paths:
            unit = path.parent.relative_to(args.trial / "components")
            for row in csv.DictReader(path.open(), delimiter="\t"):
                section, evidence = classify(row["global"], btf, elf)
                output.writerow((unit, row["global"], section, evidence))


if __name__ == "__main__":
    main()
