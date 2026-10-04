#!/usr/bin/env python3
"""Separate source-bearing cut entries from admitted diagnostic probes.

DWARF ranges identify retained source instructions after entry inlining. This
is a static presence audit, not proof that a workload executes those ranges.
"""

import argparse
import csv
from pathlib import Path
import re
import subprocess
import sys


sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "runtime"))
from audit_cut_probe import object_for, probe_status  # noqa: E402


def reachable_entry(disassembly):
    section = re.search(
        r"(?ms)^Disassembly of section syscall:\n(.*?)(?=^Disassembly of section |\Z)",
        disassembly)
    if not section:
        return set()
    instructions = {}
    for line in section[1].splitlines():
        match = re.match(r"\s*(\d+):\t[0-9a-f]{2} .*\t([^\t]+)$", line)
        if match:
            instructions[int(match[1])] = match[2]
    pending, seen = [0], set()
    while pending:
        pc = pending.pop()
        if pc in seen or pc not in instructions:
            continue
        seen.add(pc)
        operation = instructions[pc]
        branch = re.search(r"goto ([+-])0x([0-9a-f]+)", operation)
        if branch:
            delta = int(branch[2], 16) * (1 if branch[1] == "+" else -1)
            pending.append(pc + 1 + delta)
        if operation != "exit" and not operation.startswith("goto "):
            pending.append(pc + (2 if operation.endswith(" ll") else 1))
    return {pc * 8 for pc in seen}


def source_ranges(debug, function):
    ranges = []
    for block in re.split(r"(?m)^0x[0-9a-f]+:", debug)[1:]:
        if not block.lstrip().startswith("DW_TAG_inlined_subroutine"):
            continue
        origin = re.search(r'DW_AT_abstract_origin[^\n]*"([^"\n]+)"', block)
        if not origin or origin[1] != function:
            continue
        low = re.search(r"DW_AT_low_pc\s+\(0x([0-9a-f]+)\)", block)
        high = re.search(r"DW_AT_high_pc\s+\(0x([0-9a-f]+)\)", block)
        if low and high:
            ranges.append((int(low[1], 16), int(high[1], 16)))
        ranges.extend((int(a, 16), int(b, 16)) for a, b in re.findall(
            r"\[0x([0-9a-f]+), 0x([0-9a-f]+)\)", block))
    return ranges


def map_only_entry(assembly):
    section = re.search(
        r"(?ms)^Disassembly of section syscall:\n(.*?)(?=^Disassembly of section |\Z)",
        assembly)
    if not section:
        return False
    operations = [line.split("\t")[-1] for line in section[1].splitlines()
                  if re.match(r"\s*\d+:\t[0-9a-f]{2} ", line)]
    calls = [operation for operation in operations if operation.startswith("call ")]
    allowed = (
        r"[wr]\d+ = (?:-?0x[0-9a-f]+(?: ll)?|[wr]\d+)",
        r"r\d+ \+= -0x[0-9a-f]+",
        r"\*\(u32 \*\)\(r10 - 0x[0-9a-f]+\) = [wr]\d+",
        r"call 0x1",
        r"if [wr]\d+ (?:==|!=) 0x0 goto [^\n]+",
        r"goto [^\n]+",
        r"exit",
    )
    return (bool(calls) and section[1].count("R_BPF_64_64\tp_entry_root") == len(calls)
            and all(any(re.fullmatch(pattern, op) for pattern in allowed)
                    for op in operations))


def constant_entry(assembly):
    section = re.search(
        r"(?ms)^Disassembly of section syscall:\n(.*?)(?=^Disassembly of section |\Z)",
        assembly)
    if not section:
        return False
    operations = [line.split("\t")[-1] for line in section[1].splitlines()
                  if re.match(r"\s*\d+:\t[0-9a-f]{2} ", line)]
    return (len(operations) == 2 and operations[-1] == "exit" and
            re.fullmatch(r"[wr]0 = -?0x[0-9a-f]+", operations[0]) is not None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coverage", type=Path, required=True)
    parser.add_argument("--objects", type=Path,
                        help="published object directory; otherwise resolve coverage evidence")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = list(csv.DictReader(args.coverage.open(), delimiter="\t"))
    counts = {}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("id", "function", "status", "reason", "source_ranges", "object"))
        for row in rows:
            if row["verified"] != "pass":
                continue
            obj = object_for(row, args.objects)
            if obj is None or not obj.is_file():
                counts["object_missing"] = counts.get("object_missing", 0) + 1
                writer.writerow((row["id"], row["function"], "object_missing", "", "", obj))
                continue
            assembly = subprocess.check_output(["llvm-objdump", "-dr", str(obj)], text=True)
            status = probe_status(assembly)
            reason = "map_only" if status == "probe_only" else status
            ranges = []
            if status == "unclassified":
                debug = subprocess.check_output([
                    "llvm-dwarfdump", "--show-children", "--name=f_probe_entry", str(obj)], text=True)
                ranges = source_ranges(debug, row["function"])
                reached = reachable_entry(assembly)
                if any(low <= pc < high for low, high in ranges for pc in reached):
                    status = "source_body"
                    reason = "reachable_dwarf_inline_range"
                elif not ranges and map_only_entry(assembly):
                    status = "probe_only"
                    reason = "map_only"
                elif not ranges and constant_entry(assembly):
                    status = "probe_only"
                    reason = "constant_return"
            counts[status] = counts.get(status, 0) + 1
            writer.writerow((row["id"], row["function"], status, reason,
                             ";".join(f"{low}:{high}" for low, high in ranges), obj))
    print(" ".join(f"{key}={value}" for key, value in sorted(counts.items())))


if __name__ == "__main__":
    main()
