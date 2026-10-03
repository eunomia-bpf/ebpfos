#!/usr/bin/env python3
"""Derive named x86 feature bits from four guest /proc/cpuinfo records.

Experiment harness only: cpufeatures.h quotes the names printed by the
kernel's /proc/cpuinfo. An unnamed feature is deliberately left unknown.
"""
import argparse
import hashlib
from pathlib import Path
import re


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guest-log", type=Path, required=True)
    parser.add_argument("--header", type=Path, required=True)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    text = args.guest_log.read_text(errors="replace")
    start = text.index("U_CPU_START")
    end = text.index("U_CPU_END", start)
    records = re.split(r"(?m)^processor\s*:\s*\d+\s*$", text[start:end])
    def values(record, field):
        match = re.search(rf"(?m)^{field}\s*:\s*(.*)$", record)
        return set(match.group(1).split()) if match else None

    flags = [values(record, "flags") for record in records[1:]]
    bugs = [values(record, "bugs") for record in records[1:]]
    if (len(flags) != 4 or None in flags or None in bugs or
            any(bits != flags[0] for bits in flags[1:]) or
            any(bits != bugs[0] for bits in bugs[1:])):
        raise ValueError("four identical guest feature and bug vectors are required")
    header = args.header.read_text()
    ncaps = int(re.search(r"(?m)^#define NCAPINTS\s+(\d+)", header).group(1))
    pattern = re.compile(r'^#define X86_FEATURE_\w+\s+\(\s*(\d+)\*32\+\s*(\d+)\)\s*'
                         r'/\* "([^"]+)"', re.M)
    names = {32 * int(word) + int(bit): name
             for word, bit, name in pattern.findall(header)}
    bug_pattern = re.compile(r'^#define X86_BUG_\w+\s+X86_BUG\((\d+)\)\s*'
                             r'/\* "([^"]+)"', re.M)
    bug_names = {32 * ncaps + int(bit): name
                 for bit, name in bug_pattern.findall(header)}
    if not names:
        raise ValueError("no named x86 feature bits in pinned header")
    lines = ["# x86 feature and bug bits named by pinned cpufeatures.h and reported by four guest CPUs",
             "# image_sha256=" + hashlib.sha256(args.image.read_bytes()).hexdigest(),
             "# cpu_count=4", "117\t1\tALWAYS"]
    lines += [f"{bit}\t{int(name in flags[0])}\t{name}"
              for bit, name in sorted(names.items()) if bit != 117]
    lines += [f"{bit}\t{int(name in bugs[0])}\t{name}"
              for bit, name in sorted(bug_names.items())]
    args.output.write_text("\n".join(lines) + "\n")
    print(f"feature_bits={len(names)} bug_bits={len(bug_names)}")


if __name__ == "__main__":
    main()
