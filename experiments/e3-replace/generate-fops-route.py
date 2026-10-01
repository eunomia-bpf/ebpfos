#!/usr/bin/env python3
"""Generate the routed file_operations method set from kernel BTF.

The component contract currently calls read_iter and write_iter. Refuse to
generate unless the kernel's BTF says both members have the same function type.
This keeps the native shim independent of pipe.c and catches ABI drift.
"""

import argparse
import re
import subprocess
from pathlib import Path


def btf_types(bpftool: str, vmlinux: str) -> dict[int, tuple[str, list[str]]]:
    raw = subprocess.check_output(
        [bpftool, "btf", "dump", "file", vmlinux, "format", "raw"], text=True
    )
    types: dict[int, tuple[str, list[str]]] = {}
    current = None
    for line in raw.splitlines():
        found = re.match(r"^\[(\d+)\] (.*)$", line)
        if found:
            current = int(found.group(1))
            types[current] = (found.group(2), [])
        elif current is not None:
            types[current][1].append(line)
    return types


def generate(types: dict[int, tuple[str, list[str]]]) -> str:
    structs = [value for value in types.values() if value[0].startswith("STRUCT 'file_operations' ")]
    if len(structs) != 1:
        raise ValueError(f"expected one file_operations BTF struct, got {len(structs)}")
    members = {}
    for line in structs[0][1]:
        found = re.match(r"\s*'([^']+)' type_id=(\d+) bits_offset=(\d+)", line)
        if found:
            members[found.group(1)] = int(found.group(2))
    methods = ("read_iter", "write_iter")
    if any(method not in members for method in methods):
        raise ValueError("file_operations lacks the component contract methods")
    if members[methods[0]] != members[methods[1]]:
        raise ValueError("read_iter and write_iter no longer share one BTF prototype")
    pointer = types[members[methods[0]]][0]
    found = re.match(r"PTR .* type_id=(\d+)", pointer)
    if not found or not types[int(found.group(1))][0].startswith("FUNC_PROTO "):
        raise ValueError("contract methods are not function pointers")
    return """/* SPDX-License-Identifier: GPL-2.0-only */
/* Generated from file_operations BTF by generate-fops-route.py. */
#ifndef _EBPFOS_FOPS_ROUTE_GENERATED_H
#define _EBPFOS_FOPS_ROUTE_GENERATED_H
#define EBPFOS_FOPS_ROUTE_METHODS(X) \\
\tX(read_iter, 1) \\
\tX(write_iter, 2)
#endif
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bpftool", required=True)
    parser.add_argument("--vmlinux", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    Path(args.output).write_text(generate(btf_types(args.bpftool, args.vmlinux)))


if __name__ == "__main__":
    main()
