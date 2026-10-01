"""Resolve a planner table against BTF and the published route method list."""

import re
from pathlib import Path

import yaml


def route_methods(header):
    """The route's generated BTF-checked X(name,id) list is the runtime ABI."""
    return {name: int(number) for name, number in re.findall(
        r"\bX\((\w+),\s*(\d+)\)", Path(header).read_text())}


def planner_table(contract, table):
    data = yaml.safe_load(Path(contract).read_text())
    if data.get("version") != "p-plan-1":
        raise ValueError("unsupported planner contract version")
    found = [item for item in data["objects"].values() if item.get("table") == table]
    if len(found) != 1:
        raise ValueError(f"planner contract needs exactly one {table} table")
    return found[0]


def resolve(btf, contract, table, route_header):
    plan = planner_table(contract, table)
    slots = {int(entry["slot"]): entry for entry in plan["entry_slots"]}
    struct_names = {entry["type"].removeprefix("struct.") for entry in slots.values()}
    if len(struct_names) != 1:
        raise ValueError(f"{table} has mixed ops types: {sorted(struct_names)}")
    struct_name = struct_names.pop()
    methods = route_methods(route_header)
    resolved = []
    for member in btf.ops(struct_name):
        entry = slots.get(member["slot"])
        if not entry:
            continue
        if member["name"] not in methods and member["name"].removeprefix("ndo_") not in methods:
            continue
        member["target"] = entry["target"]
        member["method_id"] = methods[member["name"].removeprefix("ndo_")]
        resolved.append(member)
    return dict(source=plan["source"], table=table, ops_type=struct_name,
                methods=resolved, method_mask=sum(1 << item["method_id"] for item in resolved))
