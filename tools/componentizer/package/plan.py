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
        raise LookupError(f"planner contract needs exactly one {table} table")
    return found[0]


def source_table(source, table):
    """Discover a table omitted from P's selected four-object cut."""
    text = Path(source).read_text()
    match = re.search(r"\bstruct\s+(\w+)\s+(?:__\w+\s+)*" + re.escape(table) +
                      r"\s*=\s*\{(.*?)\n\};", text, re.S)
    if not match:
        raise ValueError(f"cannot find initializer for {table} in {source}")
    ops_type, initializer = match.groups()
    aliases = dict(re.findall(r"^#define\s+(\w+)\s+(\w+)\s*$", text, re.M))
    targets = {}
    for member, target in re.findall(r"\.([A-Za-z_]\w*)\s*=\s*([A-Za-z_]\w*)", initializer):
        while target in aliases:
            target = aliases[target]
        targets[member] = target
    return ops_type, targets


def resolve(btf, contract, table, route_header, source=None):
    try:
        plan = planner_table(contract, table)
    except LookupError:
        if source is None:
            raise
        struct_name, targets = source_table(source, table)
        source_name = str(source)
        origin = "source_initializer"
        slots = None
    else:
        slots = {int(entry["slot"]): entry for entry in plan["entry_slots"]}
        struct_names = {entry["type"].removeprefix("struct.") for entry in slots.values()}
        if len(struct_names) != 1:
            raise ValueError(f"{table} has mixed ops types: {sorted(struct_names)}")
        struct_name = struct_names.pop()
        source_name = plan["source"]
        origin = "planner"
    methods = route_methods(route_header)
    resolved = []
    selected = set(methods) | {"ndo_" + name for name in methods}
    for member in btf.ops(struct_name, selected):
        target = slots.get(member["slot"], {}).get("target") if slots is not None else targets.get(member["name"])
        if not target:
            continue
        if member["name"] not in methods and member["name"].removeprefix("ndo_") not in methods:
            continue
        member["target"] = target
        member["method_id"] = methods[member["name"].removeprefix("ndo_")]
        resolved.append(member)
    return dict(source=source_name, table=table, ops_type=struct_name,
                origin=origin,
                methods=resolved, method_mask=sum(1 << item["method_id"] for item in resolved))
