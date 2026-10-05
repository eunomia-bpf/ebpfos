#!/usr/bin/env python3
"""Resolve M3 field-owner candidates against the matching image BTF.

This emits declaration inputs, not write authority. The program-type hook
must still bind each declaration to the owning component at verification.
"""

import argparse
import csv
import gzip
import json
import subprocess


MODIFIERS = {"TYPEDEF", "CONST", "VOLATILE", "RESTRICT", "TYPE_TAG"}
SCALARS = {"INT", "ENUM", "ENUM64"}
FIELDS = ("program_type", "component", "type_btf_id", "type_version",
          "field", "offset", "size", "writer_source", "writer_functions")


def scalar_size(types, ident):
    while ident and types[ident]["kind"] in MODIFIERS:
        ident = types[ident]["type_id"]
    typ = types.get(ident, {})
    return typ.get("size", 0) if typ.get("kind") in SCALARS else 0


def declarations(manifest, ownership, types):
    components = {component["id"]: component["object_type"]
                  for component in manifest["components"]}
    versions = {(name, version["version"]): version
                for name, entries in manifest["type_versions"].items()
                for version in entries}
    for row in ownership:
        if (row["status"] != "single_source_candidate" or
                row["owning_component"] != row["candidate_component"] or
                components.get(row["owning_component"]) != row["object_type"] or
                len(row["writer_sources"].split(",")) != 1):
            continue
        version = versions.get((row["object_type"], row["type_version"]))
        if not version:
            continue
        typ = types.get(version["btf_id"], {})
        if typ.get("kind") != "STRUCT":
            continue
        matches = [member for member in typ["members"]
                   if member["name"] == row["field"]]
        if len(matches) != 1:
            continue
        member = matches[0]
        bit_offset = member["bits_offset"]
        size = scalar_size(types, member["type_id"])
        if (member.get("bitfield_size", 0) or row["bitfield_size"] != "0" or
                str(bit_offset) != row["bits_offset"] or bit_offset % 8 or
                str(member["type_id"]) not in row["btf_type_ids"].split(",") or
                size not in (1, 2, 4, 8) or
                bit_offset // 8 + size > typ["size"]):
            continue
        yield ("SYSCALL", row["owning_component"], version["btf_id"],
               version["version"], row["field"], bit_offset // 8, size,
               row["writer_sources"], row["writer_functions"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--ownership", required=True)
    parser.add_argument("--btf", required=True)
    parser.add_argument("--bpftool", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    with gzip.open(args.manifest, "rt") as stream:
        manifest = json.load(stream)
    with open(args.ownership, newline="") as stream:
        ownership = list(csv.DictReader(stream, delimiter="\t"))
    dump = subprocess.check_output([args.bpftool, "-j", "btf", "dump", "file",
                                    args.btf, "format", "raw"])
    types = {typ["id"]: typ for typ in json.loads(dump)["types"]}
    rows = sorted(set(declarations(manifest, ownership, types)))
    with open(args.out, "w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(rows)
    print(f"scalar_declaration_candidates={len(rows)}")


if __name__ == "__main__":
    main()
