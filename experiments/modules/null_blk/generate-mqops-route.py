#!/usr/bin/env python3
"""Generate the blk_mq_ops request route contract from kernel BTF."""
import argparse
import re
import subprocess
from pathlib import Path


def generate(raw, method="queue_rq"):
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
               if item[0].startswith("STRUCT 'blk_mq_ops' ")]
    if len(structs) != 1:
        raise ValueError("expected one blk_mq_ops BTF type")
    member = next((line for line in structs[0][1]
                   if line.lstrip().startswith(f"'{method}' ")), None)
    if member is None:
        raise ValueError(f"{method} is absent")
    pointer_id = int(re.search(r"type_id=(\d+)", member)[1])
    pointer = types[pointer_id][0]
    proto_id = int(re.search(r"type_id=(\d+)", pointer)[1])
    proto, args = types[proto_id]
    expected_args = {"queue_rq": ("blk_mq_hw_ctx", "blk_mq_queue_data"),
                     "complete": ("request",)}[method]
    if not pointer.startswith("PTR ") or not proto.startswith(
            "FUNC_PROTO '(anon)' ret_type_id=") or f"vlen={len(expected_args)}" not in proto:
        raise ValueError(f"{method} argument count changed")
    for line, expected in zip(args, expected_args):
        arg_pointer_id = int(re.search(r"type_id=(\d+)", line)[1])
        arg_pointer = types[arg_pointer_id][0]
        arg_id = int(re.search(r"type_id=(\d+)", arg_pointer)[1])
        if types[arg_id][0].startswith("CONST "):
            arg_id = int(re.search(r"type_id=(\d+)", types[arg_id][0])[1])
        if not arg_pointer.startswith("PTR ") or not types[arg_id][0].startswith(
                f"STRUCT '{expected}' "):
            raise ValueError(f"{method} argument must point to {expected}")
    if method == "complete":
        return """/* SPDX-License-Identifier: GPL-2.0-only */
/* Generated from blk_mq_ops BTF. */
#ifndef _EBPFOS_RESTRICTED_BLOCK_ROUTE_GENERATED_H
#define _EBPFOS_RESTRICTED_BLOCK_ROUTE_GENERATED_H
#define EBPFOS_RESTRICTED_BLOCK_METHODS(X) X(complete, 1)
#endif
"""
    return """/* SPDX-License-Identifier: GPL-2.0-only */
/* Generated from blk_mq_ops BTF. */
#ifndef _EBPFOS_MQOPS_ROUTE_GENERATED_H
#define _EBPFOS_MQOPS_ROUTE_GENERATED_H
#define EBPFOS_MQOPS_ROUTE_METHODS(X) X(queue_rq, 1)
#endif
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bpftool", required=True)
    parser.add_argument("--vmlinux", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--method", choices=("queue_rq", "complete"),
                        default="queue_rq")
    args = parser.parse_args()
    raw = subprocess.check_output(
        [args.bpftool, "btf", "dump", "file", args.vmlinux, "format", "raw"],
        text=True)
    args.output.write_text(generate(raw, args.method))


if __name__ == "__main__":
    main()
