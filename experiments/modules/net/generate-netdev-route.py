#!/usr/bin/env python3
"""Generate the routed net_device_ops method after checking pinned kernel BTF."""
import argparse
import re
import subprocess
from pathlib import Path


def types_from_btf(bpftool: str, vmlinux: str):
    raw = subprocess.check_output(
        [bpftool, "btf", "dump", "file", vmlinux, "format", "raw"], text=True
    )
    types = {}
    current = None
    for line in raw.splitlines():
        match = re.match(r"^\[(\d+)\] (.*)$", line)
        if match:
            current = int(match.group(1))
            types[current] = (match.group(2), [])
        elif current is not None:
            types[current][1].append(line)
    return types


def pointee(types, type_id):
    match = re.match(r"PTR .* type_id=(\d+)$", types[type_id][0])
    if not match:
        raise ValueError(f"BTF type {type_id} is not a pointer")
    return int(match.group(1))


def generate(types):
    matches = [value for value in types.values()
               if value[0].startswith("STRUCT 'net_device_ops' ")]
    if len(matches) != 1:
        raise ValueError("expected one net_device_ops BTF struct")
    member = next((re.match(r"\s*'ndo_start_xmit' type_id=(\d+) bits_offset=(\d+)", line)
                   for line in matches[0][1] if "'ndo_start_xmit'" in line), None)
    if not member or int(member.group(2)) % 8:
        raise ValueError("missing or misaligned ndo_start_xmit")
    prototype = types[pointee(types, int(member.group(1)))]
    if not prototype[0].startswith("FUNC_PROTO ") or len(prototype[1]) != 2:
        raise ValueError("ndo_start_xmit must have two arguments")
    args = [int(re.search(r"type_id=(\d+)", line).group(1))
            for line in prototype[1]]
    if not types[pointee(types, args[0])][0].startswith("STRUCT 'sk_buff' ") or \
       not types[pointee(types, args[1])][0].startswith("STRUCT 'net_device' "):
        raise ValueError("ndo_start_xmit pointer types changed")
    ret = int(re.search(r"ret_type_id=(\d+)", prototype[0]).group(1))
    if not types[ret][0].startswith("TYPEDEF 'netdev_tx_t' "):
        raise ValueError("ndo_start_xmit return type changed")
    return """/* SPDX-License-Identifier: GPL-2.0-only */
/* Generated from net_device_ops BTF by generate-netdev-route.py. */
#ifndef _EBPFOS_NETDEV_ROUTE_GENERATED_H
#define _EBPFOS_NETDEV_ROUTE_GENERATED_H
#define EBPFOS_NETDEV_ROUTE_METHODS(X) \\
\tX(start_xmit, 1)
#endif
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bpftool", required=True)
    parser.add_argument("--vmlinux", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    Path(args.output).write_text(generate(types_from_btf(args.bpftool, args.vmlinux)))


if __name__ == "__main__":
    main()
