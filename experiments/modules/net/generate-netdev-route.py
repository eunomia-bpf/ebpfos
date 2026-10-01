#!/usr/bin/env python3
"""Generate supported net_device_ops methods after checking pinned kernel BTF."""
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


METHODS = (
    ("start_xmit", 1, ("sk_buff*", "net_device*"), "netdev_tx_t"),
    ("validate_addr", 2, ("net_device*",), "int"),
    ("set_rx_mode_async", 3, ("net_device*", "netdev_hw_addr_list*",
                               "netdev_hw_addr_list*"), "void"),
    ("set_mac_address", 4, ("net_device*", "void*"), "int"),
    ("get_stats64", 5, ("net_device*", "rtnl_link_stats64*"), "void"),
    ("change_carrier", 6, ("net_device*", "bool"), "int"),
    ("get_iflink", 7, ("const net_device*",), "int"),
)


def type_name(types, type_id):
    if not type_id:
        return "void"
    kind = types[type_id][0]
    if kind.startswith("CONST "):
        return "const " + type_name(types, int(re.search(r"type_id=(\d+)", kind).group(1)))
    if kind.startswith("PTR "):
        return type_name(types, pointee(types, type_id)) + "*"
    match = re.match(r"(?:STRUCT|TYPEDEF|INT) '([^']+)' ", kind)
    if not match:
        raise ValueError(f"unexpected BTF type: {kind}")
    return match.group(1)


def generate(types):
    matches = [value for value in types.values()
               if value[0].startswith("STRUCT 'net_device_ops' ")]
    if len(matches) != 1:
        raise ValueError("expected one net_device_ops BTF struct")
    members = {}
    for line in matches[0][1]:
        found = re.match(r"\s*'([^']+)' type_id=(\d+) bits_offset=(\d+)", line)
        if found:
            members[found.group(1)] = (int(found.group(2)), int(found.group(3)))
    for method, _, expected_args, expected_return in METHODS:
        member = members.get("ndo_" + method)
        if not member or member[1] % 8:
            raise ValueError(f"missing or misaligned ndo_{method}")
        prototype = types[pointee(types, member[0])]
        if not prototype[0].startswith("FUNC_PROTO "):
            raise ValueError(f"ndo_{method} is not a function pointer")
        args = tuple(type_name(types, int(re.search(r"type_id=(\d+)", line).group(1)))
                     for line in prototype[1])
        result = type_name(types, int(re.search(r"ret_type_id=(\d+)",
                                               prototype[0]).group(1)))
        if args != expected_args or result != expected_return:
            raise ValueError(f"ndo_{method} ABI changed: {args} -> {result}")
    lines = ["/* SPDX-License-Identifier: GPL-2.0-only */",
             "/* Generated from net_device_ops BTF by generate-netdev-route.py. */",
             "#ifndef _EBPFOS_NETDEV_ROUTE_GENERATED_H",
             "#define _EBPFOS_NETDEV_ROUTE_GENERATED_H",
             "#define EBPFOS_NETDEV_ROUTE_METHODS(X) \\"]
    for index, (method, number, _, _) in enumerate(METHODS):
        line = f"\tX({method}, {number})"
        if index + 1 < len(METHODS):
            line += " \\"
        lines.append(line)
    lines.append("#endif")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bpftool", required=True)
    parser.add_argument("--vmlinux", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    Path(args.output).write_text(generate(types_from_btf(args.bpftool, args.vmlinux)))


if __name__ == "__main__":
    main()
