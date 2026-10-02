#!/usr/bin/env python3
"""Experiment-only descriptor reconstruction from DWARF and pointer bindings."""

import argparse
import json
import re
import subprocess
from pathlib import Path


FIELD = re.compile(
    r"^\s*(?P<type>.+?)\s+(?P<name>[A-Za-z_][A-Za-z_0-9]*)"
    r"(?:\[(?P<count>\d+)\])?;\s+/\*\s+"
    r"(?P<offset>\d+)\s+(?P<size>\d+)\s+\*/"
)
SIZE = re.compile(r"/\* size: (?P<size>\d+),.*members: (?P<members>\d+)")


def read_layout(obj: Path, name: str):
    output = subprocess.run(
        ["pahole", "-F", "dwarf", "-C", name, str(obj)],
        check=True, capture_output=True, text=True,
    ).stdout
    fields = {}
    total_size = member_count = None
    for line in output.splitlines():
        member = FIELD.match(line)
        if member:
            field_name = member["name"]
            if field_name in fields:
                raise ValueError(f"duplicate {name} field: {field_name}")
            fields[field_name] = {
                "type": " ".join(member["type"].split()).replace(" *", "*"),
                "count": int(member["count"] or 1),
                "offset": int(member["offset"]),
                "size": int(member["size"]),
            }
        elif ";" in line and "/*" in line and line.rstrip().endswith("*/"):
            raise ValueError(f"unsupported {name} member: {line.strip()}")
        summary = SIZE.search(line)
        if summary:
            total_size = int(summary["size"])
            member_count = int(summary["members"])
    if not fields or total_size is None or len(fields) != member_count:
        raise ValueError(f"incomplete {name} layout in {obj}")
    for field_name, field in fields.items():
        if field["offset"] + field["size"] > total_size:
            raise ValueError(f"{name}.{field_name} is outside the struct")
    return total_size, fields


def canonical_type(name: str):
    if name in {"u32", "unsigned int", "unsigned"}:
        return "u32"
    return name


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("object", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--descriptor-object", type=Path)
    parser.add_argument("--pointer", action="append", default=[])
    parser.add_argument("--scalar", action="append", default=[])
    parser.add_argument("--capacity", action="append", default=[])
    args = parser.parse_args()
    descriptor_size, descriptor = read_layout(
        args.descriptor_object or args.object, "__kfifo"
    )
    state_size, state = read_layout(args.object, "state_value")
    pointers = {}
    for item in args.pointer:
        source, separator, target = item.partition("=")
        if not separator or not source or not target or source in pointers:
            raise ValueError(f"invalid or repeated pointer binding: {item}")
        pointers[source] = target
    scalar_targets = {}
    for item in args.scalar:
        source, separator, target = item.partition("=")
        if not separator or not source or not target or source in scalar_targets:
            raise ValueError(f"invalid or repeated scalar binding: {item}")
        scalar_targets[source] = target
    capacities = {}
    for item in args.capacity:
        source, separator, count = item.partition("=")
        if (not separator or not source or not count.isdecimal() or
            int(count) == 0 or source in capacities):
            raise ValueError(f"invalid or repeated capacity binding: {item}")
        capacities[source] = int(count)

    scalars = []
    bindings = []
    matched_scalars = set()
    for name, field in descriptor.items():
        if "*" in field["type"]:
            if name not in pointers:
                raise ValueError(f"unbound descriptor pointer: {name}")
            target_name = pointers.pop(name)
            target = state.get(target_name)
            if target is None or target["type"] != "unsigned char" or target["count"] < 1:
                raise ValueError(f"pointer target is not a byte array: {target_name}")
            required = capacities.pop(name, None)
            if required is not None and target["count"] < required:
                raise ValueError(
                    f"pointer target too short: {name} -> {target_name}: "
                    f"required {required} bytes, found {target['count']}"
                )
            binding = {"descriptor": name, "state": target_name,
                       "descriptor_offset": field["offset"],
                       "state_offset": target["offset"],
                       "target_count": target["count"]}
            if required is not None:
                binding["required_capacity"] = required
            bindings.append(binding)
            continue
        target_name = scalar_targets.pop(name, name)
        if target_name in matched_scalars:
            raise ValueError(f"multiple descriptor scalars map to {target_name}")
        target = state.get(target_name)
        if (canonical_type(field["type"]) != "u32" or field["count"] != 1 or
            target is None or canonical_type(target["type"]) != "u32" or
            target["count"] != 1 or target["size"] != field["size"]):
            raise ValueError(f"unsupported scalar binding: {name} -> {target_name}")
        matched_scalars.add(target_name)
        scalars.append({"descriptor": name, "state": target_name,
                        "descriptor_offset": field["offset"],
                        "state_offset": target["offset"]})
    if pointers:
        raise ValueError(f"bindings for absent pointers: {sorted(pointers)}")
    if scalar_targets:
        raise ValueError(f"bindings for absent scalars: {sorted(scalar_targets)}")
    if capacities:
        raise ValueError(f"capacities for absent pointers: {sorted(capacities)}")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    plan = {"descriptor_size": descriptor_size, "state_size": state_size,
            "scalars": scalars, "pointers": bindings}
    (args.output_dir / "binding-plan.json").write_text(
        json.dumps(plan, indent=2) + "\n"
    )
    header = [
        "// SPDX-License-Identifier: MIT",
        "// Generated from object DWARF and explicit pointer bindings.",
        "static __attribute__((always_inline)) void",
        "fifo_bind_from_state(struct __kfifo *descriptor, struct state_value *state)",
        "{",
    ]
    header += [f'    descriptor->{item["descriptor"]} = '
               f'state->{item["state"]};' for item in scalars + bindings]
    header += [
        "}",
        "static __attribute__((always_inline)) void",
        "fifo_commit_to_state(struct state_value *state, struct __kfifo *descriptor)",
        "{",
    ]
    header += [f'    state->{item["state"]} = '
               f'descriptor->{item["descriptor"]};' for item in scalars]
    header += ["}"]
    (args.output_dir / "fifo_binding.h").write_text("\n".join(header) + "\n")
    print(f"descriptor_size={descriptor_size} state_size={state_size} "
          f"scalars={len(scalars)} pointers={len(bindings)}")


if __name__ == "__main__":
    main()
