#!/usr/bin/env python3
"""Generate the block_device_operations route contract from kernel BTF."""
import argparse
import re
import subprocess
from pathlib import Path


def generate(raw):
    types = {}
    current = None
    for line in raw.splitlines():
        match = re.match(r"^\[(\d+)\] (.*)$", line)
        if match:
            current = int(match[1])
            types[current] = [match[2], []]
        elif current is not None:
            types[current][1].append(line)
    structs = [item for item in types.values()
               if item[0].startswith("STRUCT 'block_device_operations' ")]
    if len(structs) != 1:
        raise ValueError("expected one block_device_operations BTF type")
    member = next((line for line in structs[0][1]
                   if line.lstrip().startswith("'submit_bio' ")), None)
    if member is None:
        raise ValueError("submit_bio is absent")
    pointer_id = int(re.search(r"type_id=(\d+)", member)[1])
    pointer = types[pointer_id][0]
    proto_id = int(re.search(r"type_id=(\d+)", pointer)[1])
    proto, args = types[proto_id]
    if not pointer.startswith("PTR ") or not proto.startswith(
            "FUNC_PROTO '(anon)' ret_type_id=0 vlen=1"):
        raise ValueError("submit_bio must be void (*)(struct bio *)")
    bio_pointer_id = int(re.search(r"type_id=(\d+)", args[0])[1])
    bio_pointer = types[bio_pointer_id][0]
    bio_id = int(re.search(r"type_id=(\d+)", bio_pointer)[1])
    if not bio_pointer.startswith("PTR ") or not types[bio_id][0].startswith(
            "STRUCT 'bio' "):
        raise ValueError("submit_bio argument is not struct bio *")
    return """/* SPDX-License-Identifier: GPL-2.0-only */
/* Generated from block_device_operations BTF. */
#ifndef _EBPFOS_BOPS_ROUTE_GENERATED_H
#define _EBPFOS_BOPS_ROUTE_GENERATED_H
#define EBPFOS_BOPS_ROUTE_METHODS(X) X(submit_bio, 1)
#endif
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bpftool", required=True)
    parser.add_argument("--vmlinux", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = subprocess.check_output(
        [args.bpftool, "btf", "dump", "file", args.vmlinux, "format", "raw"],
        text=True)
    args.output.write_text(generate(raw))


if __name__ == "__main__":
    main()
