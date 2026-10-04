#!/usr/bin/env python3
"""Generate a one-time C migration between two BTF struct layouts.

Fields with the same name and complete type are copied at their respective
offsets. Added fields start at zero. Removed, changed or bitfield members fail
generation; such changes need an explicit migration policy.
"""

import argparse
import gzip
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "discovery"))
from generate import load_btf  # noqa: E402


def types_in(bpftool, path):
    raw = subprocess.check_output([str(bpftool), "-j", "btf", "dump", "file",
                                   str(path), "format", "raw"])
    return {item["id"]: item for item in json.loads(raw)["types"]}


def type_shape(types, type_id, visiting=frozenset()):
    if not type_id:
        return ("void",)
    item = types[type_id]
    kind = item["kind"]
    if type_id in visiting:
        return ("recursive", kind, item.get("name"))
    visiting = visiting | {type_id}
    if kind == "PTR":
        target = types.get(item["type_id"], {})
        if target.get("kind") in {"STRUCT", "UNION"} and \
                target.get("name") not in {None, "", "(anon)"}:
            return ("ptr", target["kind"], target["name"])
        return ("ptr", type_shape(types, item["type_id"], visiting))
    if kind in {"CONST", "VOLATILE", "RESTRICT", "TYPEDEF", "TYPE_TAG"}:
        return (kind, item.get("name"), type_shape(types, item["type_id"], visiting))
    if kind == "ARRAY":
        return (kind, item["nr_elems"], type_shape(types, item["type_id"], visiting))
    if kind in {"STRUCT", "UNION"}:
        return (kind, item["name"], item["size"],
                tuple((m["name"], m["bits_offset"], m.get("bitfield_size", 0),
                       type_shape(types, m["type_id"], visiting))
                      for m in item.get("members", [])))
    if kind == "FUNC_PROTO":
        return (kind, type_shape(types, item["ret_type_id"], visiting),
                tuple(type_shape(types, p["type_id"], visiting)
                      for p in item.get("params", [])))
    if kind in {"ENUM", "ENUM64"}:
        return (kind, item.get("name"), item.get("size"), item.get("encoding"),
                tuple((value["name"], value["val"])
                      for value in item.get("values", [])))
    if kind == "INT":
        return (kind, item.get("name"), item["size"], item.get("encoding"),
                item.get("bits_offset", 0),
                item.get("nr_bits", item["size"] * 8))
    return (kind, item.get("name"), item.get("size"), item.get("encoding"))


def size_of(types, type_id):
    item = types[type_id]
    kind = item["kind"]
    if kind == "PTR":
        return 8
    if kind in {"CONST", "VOLATILE", "RESTRICT", "TYPEDEF", "TYPE_TAG"}:
        return size_of(types, item["type_id"])
    if kind == "ARRAY":
        return item["nr_elems"] * size_of(types, item["type_id"])
    if "size" in item:
        return item["size"]
    raise ValueError(f"type {type_id} has no fixed size")


def one_struct(types, name):
    found = []
    for item in types.values():
        if item.get("name") != name:
            continue
        if item["kind"] == "STRUCT":
            found.append(item)
        elif item["kind"] == "TYPEDEF":
            target = types[item["type_id"]]
            while target["kind"] in {"CONST", "VOLATILE", "RESTRICT", "TYPE_TAG", "TYPEDEF"}:
                target = types[target["type_id"]]
            if target["kind"] == "STRUCT" and target["name"] in {"", "(anon)"}:
                found.append(target)
    if len(found) != 1:
        raise ValueError(f"struct or typedef {name}: expected one BTF layout, found {len(found)}")
    return found[0]


def integer_base(types, type_id):
    item = types[type_id]
    while item["kind"] in {"CONST", "VOLATILE", "RESTRICT", "TYPEDEF", "TYPE_TAG"}:
        item = types[item["type_id"]]
    return item


def check_field_ranges(fields, struct_size, layout):
    occupied = []
    for name, offset, size in sorted(fields, key=lambda entry: entry[1]):
        if size <= 0 or offset < 0 or offset + size > struct_size:
            raise ValueError(f"{layout} field {name} is outside its BTF size")
        if occupied and offset < occupied[-1][1]:
            raise ValueError(f"{layout} fields {occupied[-1][0]} and {name} overlap")
        occupied.append((name, offset + size))


def owner_pointer(types, owner_name, child_name):
    owner = one_struct(types, owner_name)
    matches = []
    for member in owner["members"]:
        pointer = types[member["type_id"]]
        while pointer["kind"] in {"CONST", "VOLATILE", "RESTRICT", "TYPEDEF", "TYPE_TAG"}:
            pointer = types[pointer["type_id"]]
        if pointer["kind"] != "PTR":
            continue
        target = types[pointer["type_id"]]
        while target["kind"] in {"CONST", "VOLATILE", "RESTRICT", "TYPEDEF", "TYPE_TAG"}:
            target = types[target["type_id"]]
        if target["kind"] == "STRUCT" and target["name"] == child_name:
            if member["bits_offset"] % 8:
                raise ValueError("unaligned owner pointer")
            matches.append((member["name"], member["bits_offset"] // 8))
    if len(matches) != 1:
        raise ValueError(f"{owner_name}: expected one pointer to {child_name}, found {len(matches)}")
    return matches[0]


def migration(bpftool, old_path, new_path, old_name, new_name,
              observe_field=None, owner_type=None):
    old_types, new_types = types_in(bpftool, old_path), types_in(bpftool, new_path)
    old, new = one_struct(old_types, old_name), one_struct(new_types, new_name)
    old_versions, _, _ = load_btf(bpftool, old_path)
    new_versions, _, _ = load_btf(bpftool, new_path)
    old_hashes = {v["version"] for v in old_versions[old_name]}
    new_hashes = {v["version"] for v in new_versions[new_name]}
    if len(old_hashes) != 1 or len(new_hashes) != 1:
        raise ValueError("migration requires one version per named type")
    added = []
    copies = []
    old_members = {m["name"]: m for m in old["members"]}
    new_members = {m["name"]: m for m in new["members"]}
    if len(old_members) != len(old["members"]) or len(new_members) != len(new["members"]):
        raise ValueError("duplicate BTF member name")
    for name, member in old_members.items():
        dest = new_members.get(name)
        if dest is None:
            raise ValueError(f"removed field {name} needs a migration policy")
        if member.get("bitfield_size", 0) or dest.get("bitfield_size", 0) or \
                member["bits_offset"] % 8 or dest["bits_offset"] % 8:
            raise ValueError(f"bitfield {name} needs a migration policy")
        if type_shape(old_types, member["type_id"]) != \
                type_shape(new_types, dest["type_id"]):
            raise ValueError(f"changed field type {name} needs a migration policy")
        size = size_of(old_types, member["type_id"])
        if size != size_of(new_types, dest["type_id"]):
            raise ValueError(f"changed field size {name}")
        copies.append((name, member["bits_offset"] // 8,
                       dest["bits_offset"] // 8, size))
    for name in new_members.keys() - old_members.keys():
        added.append(name)
    if not added:
        raise ValueError("new BTF layout has no added field")
    added_fields = []
    for name in sorted(added):
        member = new_members[name]
        if member.get("bitfield_size", 0) or member["bits_offset"] % 8:
            raise ValueError(f"added bitfield {name} needs a migration policy")
        added_fields.append((name, member["bits_offset"] // 8,
                             size_of(new_types, member["type_id"])))
    check_field_ranges([(name, old_offset, size)
                        for name, old_offset, _, size in copies],
                       old["size"], "old")
    check_field_ranges([(name, new_offset, size)
                        for name, _, new_offset, size in copies] + added_fields,
                       new["size"], "new")
    observed = None
    if observe_field is not None:
        copied = next((entry for entry in copies if entry[0] == observe_field), None)
        if copied is None or copied[3] not in {4, 8} or \
                integer_base(old_types, old_members[observe_field]["type_id"])["kind"] != "INT":
            raise ValueError("observed field must be a copied four- or eight-byte integer")
        observed = {"name": observe_field, "old_offset": copied[1],
                    "new_offset": copied[2], "size": copied[3]}
    owner = owner_pointer(old_types, owner_type, old_name) if owner_type else None
    lines = [
        "/* Generated from matching BTF layouts; do not edit. */",
        "#pragma once", "#include <errno.h>", "#include <stddef.h>",
        "#include <stdint.h>", "#include <string.h>",
        f'#define GM_FROM_VERSION "{next(iter(old_hashes))}"',
        f'#define GM_TO_VERSION "{next(iter(new_hashes))}"',
        f'#define GM_OLD_TYPE "{old_name}"',
        f'#define GM_NEW_TYPE "{new_name}"',
        f"#define GM_OLD_SIZE {old['size']}", f"#define GM_NEW_SIZE {new['size']}",
    ]
    if len(added_fields) == 1:
        _, offset, size = added_fields[0]
        lines += [f"#define GM_ADDED_OFFSET {offset}", f"#define GM_ADDED_SIZE {size}"]
    if observed:
        lines += [f'#define GM_OBSERVED_NAME "{observed["name"]}"',
                  f'#define GM_OBSERVED_OLD_OFFSET {observed["old_offset"]}',
                  f'#define GM_OBSERVED_OFFSET {observed["new_offset"]}',
                  f'#define GM_OBSERVED_SIZE {observed["size"]}']
    if owner:
        lines += [f'#define GM_OWNER_TYPE "{owner_type}"',
                  f'#define GM_OWNER_POINTER_OFFSET {owner[1]}']
    lines += [
        "static inline int gm_migrate_generated(const void *source, size_t source_size,",
        "                                       void *target, size_t target_size)",
        "{",
        "    uintptr_t a = (uintptr_t)source, b = (uintptr_t)target;",
        "    if (!source || !target || source_size < GM_OLD_SIZE || target_size < GM_NEW_SIZE)",
        "        return -EINVAL;",
        "    if (a < b + GM_NEW_SIZE && b < a + GM_OLD_SIZE) return -EINVAL;",
        "    memset(target, 0, GM_NEW_SIZE);",
    ]
    for name, src, dst, size in copies:
        lines.append(f"    memcpy((char *)target + {dst}, (const char *)source + {src}, {size}); /* {name} */")
    lines += ["    return 0;", "}", ""]
    return "\n".join(lines), {"old_type": old_name, "new_type": new_name,
                               "from": next(iter(old_hashes)),
                               "to": next(iter(new_hashes)), "copied": len(copies),
                               "added": added_fields, "old_size": old["size"],
                               "new_size": new["size"], "observed": observed,
                               "owner": {"type": owner_type, "field": owner[0],
                                         "offset": owner[1]} if owner else None}


def bind_component(report, old_name, manifest):
    components = [item for item in manifest["components"]
                  if item["object_type"] == old_name]
    if len(components) != 1:
        raise ValueError(f"{old_name}: expected one discovered component, found {len(components)}")
    component = components[0]
    if component["owned_type_version"] != report["from"]:
        raise ValueError(f"{old_name}: live BTF layout differs from component version")
    report["component"] = component["id"]
    return report


def provider_source(report, probe_path):
    """Generate diagnostic providers using the BTF-selected copied/new fields."""
    source = probe_path.read_text()
    source = source[:source.index("static __attribute__((noinline)) u32 digest")]
    source += """
/* Generated diagnostic accessor; field offsets come from matching BTF. */
#include "gm-version-layout.h"
#ifdef GM_PROVIDER_OLD
#undef GM_NEW_SIZE
#define GM_NEW_SIZE GM_OLD_SIZE
#undef GM_OBSERVED_OFFSET
#define GM_OBSERVED_OFFSET GM_OBSERVED_OLD_OFFSET
#endif
struct gm_frame {
    u32 version, flags; u64 method_id, object_id, epoch;
    u32 input_size, output_capacity; u8 input[128];
    int status; u32 output_size; u8 output[128];
};
SEC("syscall") int gm_version_provider(struct gm_frame *frame)
{
    u64 handle = frame->object_id, owner_handle = handle + 1;
    u32 *offset = map_lookup(&z_component_roots, &handle);
    u32 *owner_offset = map_lookup(&z_component_roots, &owner_handle);
    u8 __arena *root;
    u64 start, added = 0, copied;
    if (frame->version != 1 || frame->input_size || frame->output_capacity < 8 ||
        (frame->method_id != 1 && frame->method_id != 2) ||
        !offset || !*offset || !owner_offset || !*owner_offset) return 22;
    asm volatile("" : : "r"(&arena) : "memory");
    start = *(u64 __arena *)(arena_address(*owner_offset) + GM_OWNER_POINTER_OFFSET);
    if (*offset < start || *offset - start >= 4096 ||
        (*offset - start) % GM_NEW_SIZE) return 22;
    root = arena_address(*offset);
#if GM_OBSERVED_SIZE == 4
    copied = *(u32 __arena *)(root + GM_OBSERVED_OFFSET);
#else
    copied = *(u64 __arena *)(root + GM_OBSERVED_OFFSET);
#endif
#ifndef GM_PROVIDER_OLD
    added = *(u64 __arena *)(root + GM_ADDED_OFFSET);
    if (frame->method_id == 2) {
        copied++; added++;
        *(u64 __arena *)(root + GM_ADDED_OFFSET) = added;
#if GM_OBSERVED_SIZE == 4
        *(u32 __arena *)(root + GM_OBSERVED_OFFSET) = copied;
#else
        *(u64 __arena *)(root + GM_OBSERVED_OFFSET) = copied;
#endif
    }
#else
    if (frame->method_id == 2) return 22;
#endif
    copied ^= added;
    frame->status = 0;
    frame->output_size = 8;
    __builtin_memcpy(frame->output, &copied, 8);
    return 0;
}
char gm_license[] SEC("license") = "GPL";
"""
    if not report["owner"] or not report["observed"] or \
            len(report["added"]) != 1 or report["added"][0][2] != 8:
        raise ValueError("diagnostic provider needs an owner, scalar observation and eight-byte addition")
    return source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bpftool", type=Path, required=True)
    parser.add_argument("--old-btf", type=Path, required=True)
    parser.add_argument("--new-btf", type=Path, required=True)
    parser.add_argument("--old-type", required=True)
    parser.add_argument("--new-type", required=True)
    parser.add_argument("--observe-field",
                        help="copied 64-bit integer to read from the upgraded object")
    parser.add_argument("--owner-type", help="struct containing one pointer to the old type")
    parser.add_argument("--component-manifest", type=Path,
                        help="require the old BTF layout to match its discovered component")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--bpf-out", type=Path,
                        help="macro-only header for a BPF consumer of one added field")
    parser.add_argument("--provider-out", type=Path,
                        help="generate old/new diagnostic accessors, not source kernel methods")
    args = parser.parse_args()
    source, report = migration(args.bpftool, args.old_btf, args.new_btf,
                               args.old_type, args.new_type, args.observe_field,
                               args.owner_type)
    if args.component_manifest:
        opener = gzip.open if args.component_manifest.suffix == ".gz" else open
        with opener(args.component_manifest, "rt") as stream:
            bind_component(report, args.old_type, json.load(stream))
    args.out.write_text(source)
    if args.bpf_out:
        if len(report["added"]) != 1:
            raise ValueError("BPF header needs exactly one added field")
        _, offset, size = report["added"][0]
        args.bpf_out.write_text(f"#define GM_ADDED_OFFSET {offset}\n"
                                f"#define GM_ADDED_SIZE {size}\n"
                                f"#define GM_OLD_SIZE {report['old_size']}\n"
                                f"#define GM_NEW_SIZE {report['new_size']}\n" +
                                (f"#define GM_OWNER_POINTER_OFFSET {report['owner']['offset']}\n"
                                 if report["owner"] else "") +
                                (f'#define GM_OBSERVED_OFFSET {report["observed"]["new_offset"]}\n'
                                 f'#define GM_OBSERVED_OLD_OFFSET {report["observed"]["old_offset"]}\n'
                                 f'#define GM_OBSERVED_SIZE {report["observed"]["size"]}\n'
                                 if report["observed"] else ""))
    if args.provider_out:
        probe = Path(__file__).resolve().parents[3] / "experiments/g-migrate/arena-probe.bpf.c"
        args.provider_out.write_text(provider_source(report, probe))
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
