#!/usr/bin/env python3
"""Generate generic routed file_operations method groups from kernel BTF."""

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
    methods = ("read_iter", "write_iter", "write", "poll", "release",
               "read", "llseek")
    if any(method not in members for method in methods):
        raise ValueError("file_operations lacks the component contract methods")
    if members["read_iter"] != members["write_iter"]:
        raise ValueError("read_iter and write_iter no longer share one BTF prototype")
    for method, argument_count in (("read_iter", 2), ("write_iter", 2),
                                   ("write", 4), ("poll", 2), ("release", 2),
                                   ("read", 4), ("llseek", 3)):
        pointer = types[members[method]][0]
        found = re.match(r"PTR .* type_id=(\d+)", pointer)
        if not found:
            raise ValueError(f"{method} is not a function pointer")
        prototype, arguments = types[int(found.group(1))]
        if not prototype.startswith("FUNC_PROTO ") or len(arguments) != argument_count:
            raise ValueError(f"{method} has an unexpected BTF prototype")
    return """/* SPDX-License-Identifier: GPL-2.0-only */
/* Generated from file_operations BTF by generate-fops-route.py. */
#ifndef _EBPFOS_FOPS_ROUTE_GENERATED_H
#define _EBPFOS_FOPS_ROUTE_GENERATED_H
#define EBPFOS_FOPS_ROUTE_ITER_METHODS(X) \\
\tX(read_iter, 1) \\
\tX(write_iter, 2)
#define EBPFOS_FOPS_ROUTE_WRITE_METHODS(X) X(write, 3)
#define EBPFOS_FOPS_ROUTE_POLL_METHODS(X) X(poll, 4)
#define EBPFOS_FOPS_ROUTE_RELEASE_METHODS(X) X(release, 5)
#define EBPFOS_FOPS_ROUTE_READ_METHODS(X) X(read, 6)
#define EBPFOS_FOPS_ROUTE_LLSEEK_METHODS(X) X(llseek, 7)
/* Keep the original iterator-only route source compatible. */
#define EBPFOS_FOPS_ROUTE_METHODS(X) EBPFOS_FOPS_ROUTE_ITER_METHODS(X)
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
