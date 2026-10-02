#!/usr/bin/env python3
"""Experiment-only field copy plan from two object files' DWARF layouts."""

import argparse
import json
import re
import subprocess
from pathlib import Path


FIELD = re.compile(
    r"^\s*(?P<type>[A-Za-z_][A-Za-z_0-9 ]*?)\s+"
    r"(?P<name>[A-Za-z_][A-Za-z_0-9]*)(?:\[(?P<count>\d+)\])?;"
    r"\s+/\*\s+(?P<offset>\d+)\s+(?P<size>\d+)\s+\*/"
)
SIZE = re.compile(r"/\* size: (?P<size>\d+),")
MEMBERS = re.compile(r"members: (?P<count>\d+)")
SCALAR_TYPES = {"u32", "unsigned char"}


def layout(path: Path, name: str):
    output = subprocess.run(
        ["pahole", "-F", "dwarf", "-C", name, str(path)],
        check=True, capture_output=True, text=True,
    ).stdout
    fields = {}
    total_size = None
    member_count = None
    for line in output.splitlines():
        member = FIELD.match(line)
        if member:
            key = member["name"]
            if key in fields:
                raise ValueError(f"duplicate {name} field: {key}")
            fields[key] = {
                "type": " ".join(member["type"].split()),
                "count": int(member["count"] or 1),
                "offset": int(member["offset"]),
                "size": int(member["size"]),
            }
            if fields[key]["type"] not in SCALAR_TYPES:
                raise ValueError(f"unsupported field type in {name}: {key}")
        elif ";" in line and "/*" in line and line.rstrip().endswith("*/"):
            raise ValueError(f"unsupported member layout in {name}: {line.strip()}")
        summary = SIZE.search(line)
        if summary:
            total_size = int(summary["size"])
            count = MEMBERS.search(line)
            if count:
                member_count = int(count["count"])
    if not fields or total_size is None or member_count is None:
        raise ValueError(f"no complete DWARF layout for {name} in {path}")
    if len(fields) != member_count:
        raise ValueError(f"unsupported or missing {name} members in {path}")
    for key, field in fields.items():
        if field["offset"] + field["size"] > total_size:
            raise ValueError(f"field outside {name}: {key}")
    return total_size, fields


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("old_object", type=Path)
    parser.add_argument("new_object", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--type", default="state_value")
    parser.add_argument("--init-u32", action="append", default=[])
    parser.add_argument("--rename", action="append", default=[])
    args = parser.parse_args()
    old_size, old_fields = layout(args.old_object, args.type)
    new_size, new_fields = layout(args.new_object, args.type)
    initializers = {}
    for item in args.init_u32:
        name, separator, literal = item.partition("=")
        if not separator or name in initializers:
            raise ValueError(f"invalid or repeated initializer: {item}")
        initializers[name] = int(literal, 0)
    renames = {}
    for item in args.rename:
        old_name, separator, new_name = item.partition("=")
        if not separator or old_name in renames or not new_name:
            raise ValueError(f"invalid or repeated rename: {item}")
        renames[old_name] = new_name
    if set(renames) - set(old_fields):
        raise ValueError(f"renames for absent old fields: {sorted(set(renames) - set(old_fields))}")

    copies = []
    matched_new = set()
    for name, old in old_fields.items():
        new_name = renames.get(name, name)
        if new_name in matched_new:
            raise ValueError(f"multiple old fields map to {new_name}")
        new = new_fields.get(new_name)
        if new is None:
            raise ValueError(f"old field has no destination: {name} -> {new_name}")
        if (old["type"], old["count"], old["size"]) != (
            new["type"], new["count"], new["size"]
        ):
            raise ValueError(f"field shape changed: {name}")
        matched_new.add(new_name)
        copies.append({"name": name, "new_name": new_name, "old": old["offset"],
                       "new": new["offset"], "size": old["size"]})

    additions = []
    for name, new in new_fields.items():
        if name in matched_new:
            if name in initializers:
                raise ValueError(f"initializer overrides copied field: {name}")
            continue
        if name not in initializers:
            raise ValueError(f"new field has no initializer: {name}")
        value = initializers.pop(name)
        if new["type"] != "u32" or new["count"] != 1 or new["size"] != 4:
            raise ValueError(f"unsupported new field initializer: {name}")
        if not 0 <= value <= 0xffffffff:
            raise ValueError(f"u32 initializer out of range: {name}")
        additions.append({"name": name, "new": new["offset"], "value": value})
    if initializers:
        raise ValueError(f"initializers for absent fields: {sorted(initializers)}")

    plan = {"type": args.type, "old_size": old_size, "new_size": new_size,
            "copies": copies, "init_u32": additions}
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "migration-plan.json").write_text(
        json.dumps(plan, indent=2) + "\n"
    )
    header = [
        "// SPDX-License-Identifier: MIT",
        "// Generated from object DWARF by generate-layout-migration.py.",
        "#include <stddef.h>",
        "#include <stdint.h>",
        f"enum {{ OLD_VALUE_SIZE = {old_size}, NEW_VALUE_SIZE = {new_size} }};",
        "struct migration_copy { size_t old_offset, new_offset, size; };",
        "static const struct migration_copy migration_copies[] = {",
    ]
    header += [f'    {{ {c["old"]}, {c["new"]}, {c["size"]} }},'
               for c in copies]
    header += [
        "};",
        "struct migration_init_u32 { size_t new_offset; uint32_t value; };",
        "static const struct migration_init_u32 migration_inits[] = {",
    ]
    header += [f'    {{ {a["new"]}, {a["value"]} }},'
               for a in additions]
    header += ["};"]
    (args.output_dir / "migration_plan.h").write_text("\n".join(header) + "\n")
    print(f"old_size={old_size} new_size={new_size} "
          f"copied_fields={len(copies)} initialized_fields={len(additions)}")


if __name__ == "__main__":
    main()
