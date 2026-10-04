#!/usr/bin/env python3
"""Resolve M3 candidate-owned scalar fields against the matching image BTF.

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
          "field", "offset", "size", "writer_source")


def scalar_size(types, ident):
    while ident and types[ident]["kind"] in MODIFIERS:
        ident = types[ident]["type_id"]
    typ = types.get(ident, {})
    return typ.get("size", 0) if typ.get("kind") in SCALARS else 0


def declarations(manifest, types):
    for component in manifest["components"]:
        if component["ownership"] != "single_source_candidate":
            continue
        for version in manifest["type_versions"].get(component["object_type"], []):
            typ = types.get(version["btf_id"], {})
            if typ.get("kind") != "STRUCT":
                continue
            members = {}
            for member in typ["members"]:
                if member["name"]:
                    members.setdefault(member["name"], []).append(member)
            layout = {}
            for entry in version["fields"]:
                layout.setdefault(entry[0], []).append(entry)
            for field, access in component["field_accesses"].items():
                matches = members.get(field, [])
                declared = layout.get(field, [])
                if (len(matches) != 1 or len(declared) != 1 or
                        not access["writers"]):
                    continue
                member = matches[0]
                bit_offset = member["bits_offset"]
                size = scalar_size(types, member["type_id"])
                if (member.get("bitfield_size", 0) or declared[0][3] or
                        bit_offset != declared[0][2]
                        or bit_offset % 8 or size not in (1, 2, 4, 8)
                        or bit_offset // 8 + size > typ["size"]):
                    continue
                sources = set(access["writer_sources"])
                if len(sources) != 1:
                    continue
                yield ("SYSCALL", component["id"], version["btf_id"],
                       version["version"], field, bit_offset // 8, size,
                       next(iter(sources)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--btf", required=True)
    parser.add_argument("--bpftool", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    with gzip.open(args.manifest, "rt") as stream:
        manifest = json.load(stream)
    dump = subprocess.check_output([args.bpftool, "-j", "btf", "dump", "file",
                                    args.btf, "format", "raw"])
    types = {typ["id"]: typ for typ in json.loads(dump)["types"]}
    rows = sorted(set(declarations(manifest, types)))
    with open(args.out, "w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(rows)
    print(f"scalar_declaration_candidates={len(rows)}")


if __name__ == "__main__":
    main()
