#!/usr/bin/env python3
"""Join whole-IR E2/P inventories with matching-image BTF into candidate components.

An exact IR write is ownership evidence, not an ownership or lifetime proof.
Components with writers in multiple source files remain explicitly ambiguous.
"""

import argparse
from collections import Counter, defaultdict
import csv
from functools import lru_cache
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess


def canonical_source(path):
    match = re.search(r"(?:^|/)(?:kernel-src|src)/(.*)", path)
    return match.group(1) if match else path


def elf_pointer_size(path):
    """Read the matching image's ABI width, which raw BTF cannot encode."""
    with Path(path).open('rb') as stream:
        ident = stream.read(5)
    if ident[:4] != b'\x7fELF' or len(ident) != 5 or ident[4] not in (1, 2):
        raise ValueError(f'{path}: expected an ELF32 or ELF64 image')
    return {1: 4, 2: 8}[ident[4]]


class FieldOffsets(defaultdict):
    """Named members at an offset, including fixed-array element boundaries."""

    def __init__(self):
        super().__init__(set)
        self.arrays = []

    def __getitem__(self, offset):
        matches = super().__getitem__(offset)
        for start, end, stride, member in self.arrays:
            if start <= offset < end and (offset - start) % stride == 0:
                matches.add(member)
        return matches


def load_btf(bpftool, path, include_field_layouts=False, pointer_size=None):
    raw = subprocess.check_output([str(bpftool), "-j", "btf", "dump", "file",
                                   str(path), "format", "raw"])
    types = {item["id"]: item for item in json.loads(raw)["types"]}

    def anonymous_struct(type_id):
        item = types[type_id]
        while item["kind"] in {"CONST", "VOLATILE", "RESTRICT", "TYPE_TAG", "TYPEDEF"}:
            item = types[item["type_id"]]
        return item if item["kind"] == "STRUCT" and item["name"] in {"", "(anon)"} else None

    def pointer_nominal(type_id, canonical=False):
        item = types.get(type_id, {})
        kind, name = item.get("kind"), item.get("name", "")
        if kind == "TYPEDEF" and name not in {"", "(anon)"} and \
                anonymous_struct(item["type_id"]) is not None:
            return f"typedef {name}"
        if kind in {"CONST", "VOLATILE", "RESTRICT", "TYPE_TAG", "TYPEDEF"}:
            target = pointer_nominal(item["type_id"], canonical)
            if kind == "TYPEDEF" and canonical:
                return target
            return f"{kind.lower()} {name}({target})" if target is not None else None
        if kind in {"STRUCT", "UNION", "ENUM", "ENUM64"} and name not in {"", "(anon)"}:
            return f"{kind.lower()} {name}"
        return None

    @lru_cache(maxsize=None)
    def shape(type_id, visiting=frozenset(), canonical=False):
        # Callable matching ignores typedef spelling; persisted layout hashes do not.
        if not type_id:
            return "void"
        item = types[type_id]
        kind = item["kind"]
        name = item.get("name", "")
        if kind in {"CONST", "VOLATILE", "RESTRICT", "TYPE_TAG", "DECL_TAG"}:
            return f"{kind.lower()}({shape(item['type_id'], visiting, canonical)})"
        if kind == "TYPEDEF":
            target = shape(item["type_id"], visiting, canonical)
            if canonical and anonymous_struct(item["type_id"]) is None:
                return target
            return f"typedef {name}({target})"
        if kind == "PTR":
            nominal = pointer_nominal(item["type_id"], canonical)
            if nominal is not None:
                return f"ptr({nominal})"
            return f"ptr({shape(item['type_id'], visiting, canonical)})"
        if kind == "ARRAY":
            return f"array[{item['nr_elems']}]({shape(item['type_id'], visiting, canonical)})"
        if kind in {"STRUCT", "UNION"}:
            if type_id in visiting:
                return f"recursive-{kind.lower()} {name}"
            fields = [(m["name"], shape(m["type_id"], visiting | {type_id}, canonical),
                       m["bits_offset"], m.get("bitfield_size", 0))
                      for m in item.get("members", [])]
            layout = json.dumps([kind, name, item["size"], fields],
                                separators=(",", ":"))
            return f"{kind.lower()} {name} layout={hashlib.sha256(layout.encode()).hexdigest()}"
        if kind == "FUNC_PROTO":
            params = [shape(p["type_id"], visiting, canonical)
                      for p in item.get("params", [])]
            return json.dumps(["fn", shape(item["ret_type_id"], visiting, canonical), params],
                              separators=(",", ":"))
        if kind in {"ENUM", "ENUM64"}:
            values = [(value["name"], value["val"])
                      for value in item.get("values", [])]
            return json.dumps([kind, name, item.get("size"), item.get("encoding"), values],
                              separators=(",", ":"))
        if kind == "INT":
            return json.dumps([kind, name, item["size"], item.get("encoding"),
                               item.get("bits_offset", 0),
                               item.get("nr_bits", item["size"] * 8)],
                              separators=(",", ":"))
        return f"{kind.lower()} {name} size={item.get('size', 0)} encoding={item.get('encoding', '')}"

    def struct_version(item, name, btf_id, alias=False):
        fields = [[m["name"], shape(m["type_id"]), m["bits_offset"],
                   m.get("bitfield_size", 0)] for m in item.get("members", [])]
        layout = {"name": name, "size": item["size"], "fields": fields}
        digest = hashlib.sha256(json.dumps(layout, sort_keys=True,
                                           separators=(",", ":")).encode()).hexdigest()
        entry = {"btf_id": btf_id, "version": digest,
                 "size": item["size"], "fields": fields,
                 "canonical_field_types": [shape(m["type_id"], canonical=True)
                                           for m in item.get("members", [])]}
        if alias:
            entry["layout_btf_id"] = item["id"]
        return entry

    versions = defaultdict(list)
    for item in types.values():
        if item["kind"] == "STRUCT" and item["name"] not in {"", "(anon)"}:
            versions[item["name"]].append(
                struct_version(item, item["name"], item["id"]))
        elif item["kind"] == "TYPEDEF" and item["name"] not in {"", "(anon)"}:
            target = anonymous_struct(item["type_id"])
            if target is not None:
                versions[item["name"]].append(
                    struct_version(target, item["name"], item["id"], alias=True))

    def named_members(item, base=0, visiting=frozenset()):
        if item["id"] in visiting:
            return []
        result = []
        for member in item.get("members", []):
            offset = base + member["bits_offset"]
            if member["name"] in {"", "(anon)"}:
                child = types[member["type_id"]]
                while child["kind"] in {"CONST", "VOLATILE", "RESTRICT",
                                       "TYPE_TAG", "TYPEDEF"}:
                    child = types[child["type_id"]]
                if child["kind"] in {"STRUCT", "UNION"}:
                    result.extend(named_members(child, offset, visiting | {item["id"]}))
            else:
                result.append((offset, member["name"], shape(member["type_id"]),
                               member.get("bitfield_size", 0), member["type_id"]))
        return result

    @lru_cache(maxsize=None)
    def sized_type(type_id):
        item = types[type_id]
        while item["kind"] in {"CONST", "VOLATILE", "RESTRICT", "TYPE_TAG", "TYPEDEF"}:
            item = types[item["type_id"]]
        if item["kind"] == "ARRAY":
            if not item["nr_elems"]:
                return 0
            size = sized_type(item["type_id"])
            return item["nr_elems"] * size if size is not None else None
        # Raw BTF omits pointer width. Only a caller with the matching ABI
        # may supply it; otherwise preserve the unknown size.
        if item["kind"] == "PTR":
            return pointer_size
        return item.get("size")

    offset_members = defaultdict(FieldOffsets)
    for name, layouts in versions.items():
        for layout in layouts:
            root = types[layout.get("layout_btf_id", layout["btf_id"])]
            members = named_members(root)
            for offset, field, field_type, bitfield_size, ident in members:
                offset_members[name][offset].add((field, field_type, bitfield_size))
                item = types[ident]
                while item["kind"] in {"CONST", "VOLATILE", "RESTRICT", "TYPE_TAG", "TYPEDEF"}:
                    item = types[item["type_id"]]
                if item["kind"] == "ARRAY" and not bitfield_size:
                    stride = (sized_type(item["type_id"]) or 0) * 8
                    end = offset + stride * item["nr_elems"]
                    if stride and end <= layout["size"] * 8:
                        offset_members[name].arrays.append(
                            (offset, end, stride, (field, field_type, 0)))
            if include_field_layouts:
                layout["named_fields"] = [
                    {"field": field, "bits_offset": offset, "btf_type": field_type,
                     "bitfield_size": bitfield_size, "btf_type_id": ident,
                     "bits_size": bitfield_size or
                     (size * 8 if (size := sized_type(ident)) is not None else None)}
                    for offset, field, field_type, bitfield_size, ident in members]

    def interface_types(type_id, visiting=frozenset()):
        if not type_id or type_id in visiting:
            return set()
        item = types[type_id]
        kind = item["kind"]
        visiting = visiting | {type_id}
        if kind == "TYPEDEF" and anonymous_struct(item["type_id"]) is not None:
            return {item["name"]}
        if kind == "STRUCT" and item["name"] not in {"", "(anon)"}:
            return {item["name"]}
        if kind in {"PTR", "CONST", "VOLATILE", "RESTRICT", "TYPE_TAG",
                    "TYPEDEF", "ARRAY"}:
            return interface_types(item["type_id"], visiting)
        if kind == "FUNC_PROTO":
            result = interface_types(item["ret_type_id"], visiting)
            for param in item.get("params", []):
                result |= interface_types(param["type_id"], visiting)
            return result
        return set()

    functions = defaultdict(list)
    for item in types.values():
        if item["kind"] == "FUNC":
            referenced = interface_types(item["type_id"])
            functions[item["name"]].append({"btf_id": item["id"],
                                             "prototype": shape(item["type_id"]),
                                             "canonical_prototype": shape(item["type_id"], canonical=True),
                                             "type_versions": {
                                                 name: next(iter(hashes)) if len(hashes) == 1
                                                 else None
                                                 for name in sorted(referenced)
                                                 if (hashes := {entry["version"] for entry
                                                               in versions.get(name, [])})}})
    return versions, functions, offset_members


def records(directory, marker):
    for path in sorted(directory.glob("*.tsv")):
        with path.open() as stream:
            for row in csv.reader(stream, delimiter="\t"):
                if len(row) >= 3 and row[0] == marker:
                    yield row[1:]


def generate(ownership, ops, btf, bpftool, busybox, elf=None):
    versions, btf_functions, offset_members = load_btf(
        bpftool, btf, pointer_size=elf_pointer_size(elf) if elf else None)
    reads, writes = defaultdict(set), defaultdict(set)
    fields = defaultdict(lambda: defaultdict(lambda: {"readers": set(), "writers": set()}))
    out_of_bounds = defaultdict(lambda: {"readers": set(), "writers": set()})
    resolved_offsets = defaultdict(lambda: {"readers": set(), "writers": set()})
    calls = defaultdict(set)
    ambiguous_identities = defaultdict(set)
    bulk_accesses = []
    for row in records(ownership, "E2IR"):
        kind = row[0]
        if ((kind == "access" and len(row) == 10) or
                (kind == "bulk_access" and len(row) == 13)) and row[6] == "exact":
            _, _, fn, struct, field, mode, _, *_ = row
            ir_field = field
            if re.fullmatch(r"@bit\d+", field):
                sizes = {entry["size"] * 8 for entry in versions.get(struct, [])}
                if sizes and int(field[4:]) >= max(sizes):
                    if "R" in mode:
                        out_of_bounds[(struct, field)]["readers"].add(fn)
                    if "W" in mode:
                        out_of_bounds[(struct, field)]["writers"].add(fn)
                    continue
                matches = offset_members[struct][int(field[4:])]
                if len(matches) == 1:
                    name, _, bitfield_size = next(iter(matches))
                    if name not in {"", "(anon)"} and not bitfield_size:
                        access = resolved_offsets[(struct, field, name)]
                        if "R" in mode:
                            access["readers"].add(fn)
                        if "W" in mode:
                            access["writers"].add(fn)
                        field = name
            if kind == "bulk_access":
                bulk_accesses.append({"function": fn, "object_type": struct,
                                      "field": field, "ir_field": ir_field,
                                      "mode": mode, "location": row[7],
                                      "operation": row[8], "range_offset": int(row[9]),
                                      "range_bytes": int(row[10]),
                                      "field_offset": int(row[11]),
                                      "field_bytes": int(row[12])})
            if "R" in mode:
                reads[fn].add(struct)
                fields[struct][field]["readers"].add(fn)
            if "W" in mode:
                writes[fn].add(struct)
                fields[struct][field]["writers"].add(fn)
        elif kind == "call" and len(row) == 4:
            calls[row[2]].add(row[3])
        elif kind == "identity_ambiguous" and len(row) == 5:
            _, _, fn, struct, field = row
            if re.fullmatch(r"@bit\d+", field):
                matches = offset_members[struct][int(field[4:])]
                if len(matches) == 1:
                    name, _, width = next(iter(matches))
                    if name not in {"", "(anon)"} and not width: field = name
            ambiguous_identities[(struct, field)].add(fn)
    sources = {}
    tables = defaultdict(lambda: {"type": "", "slots": set(),
                                  "slot_sites": set(),
                                  "stores": set(), "store_sites": set(),
                                  "static_store_sites": set(),
                                  "call_users": set(),
                                  "static_bindings": set(),
                                  "retention_refs": set()})
    signatures = {}
    function_kinds = defaultdict(set)
    callback_sites = Counter()
    for row in records(ops, "PPLAN"):
        kind = row[0]
        if kind == "function_source" and len(row) == 4:
            sources[row[2]] = canonical_source(row[3])
        elif kind == "signature" and len(row) == 5:
            signatures[row[2]] = row[3]
            function_kinds[row[2]].add(row[4])
        elif kind == "table" and len(row) == 6:
            _, _, table, typ, index, fn = row
            tables[table]["type"] = typ
            tables[table]["slots"].add(fn)
            tables[table]["slot_sites"].add((int(index), fn))
        elif kind == "table_use" and len(row) == 9:
            if row[4] == "store":
                tables[row[3]]["stores"].add(row[2])
                tables[row[3]]["store_sites"].add(
                    (row[2], row[5], int(row[6]), int(row[7]), int(row[8])))
            elif row[4] == "call_arg":
                tables[row[3]]["call_users"].add(row[2])
        elif kind == "table_binding" and len(row) == 4:
            if row[3] in {"llvm.used", "llvm.compiler.used"}:
                tables[row[2]]["retention_refs"].add(row[3])
            else:
                tables[row[2]]["static_bindings"].add(row[3])
        elif kind == "table_static_store" and len(row) == 8:
            if row[7] in {"llvm.used", "llvm.compiler.used"}:
                tables[row[2]]["retention_refs"].add(row[7])
            else:
                tables[row[2]]["static_store_sites"].add(
                    (row[7], row[3], int(row[4]), int(row[5]), int(row[6])))
        elif kind == "callback_arg" and len(row) == 6:
            callback_sites[(row[2], row[3], int(row[4]), row[5])] += 1
    writers = defaultdict(set)
    for fn, structs in writes.items():
        for struct in structs:
            writers[struct].add(fn)

    def type_version(name):
        matches = {entry["version"] for entry in versions.get(name, [])}
        return next(iter(matches)) if len(matches) == 1 else None

    btf_slots = defaultdict(set)
    for name, layouts in versions.items():
        if type_version(name) is None:
            continue
        for layout in layouts:
            for index, field_type in enumerate(layout["canonical_field_types"]):
                btf_slots[(index, field_type)].add(name)

    def table_type_from_field(item, site):
        _, ir_type, _, offset, size = site
        if not item["slot_sites"] or not ir_type.startswith("struct.") or \
                offset < 0 or size < 0:
            return None
        struct = ir_type.removeprefix("struct.")
        if type_version(struct) is None:
            return None
        matches = set()
        for layout in versions[struct]:
            if layout["size"] != size:
                continue
            for field in layout["fields"]:
                if field[2] != offset * 8 or not field[1].startswith("ptr("):
                    continue
                pointee = re.fullmatch(r"ptr\((?:const \(anon\)\()?struct ([\w.]+)\)+",
                                       field[1])
                if not pointee:
                    continue
                name = pointee[1]
                if type_version(name) is None:
                    continue
                if all(all(slot < len(table_layout["fields"]) and
                           table_layout["fields"][slot][1].startswith('ptr(["fn"')
                           for slot, _ in item["slot_sites"])
                       for table_layout in versions[name]):
                    matches.add(name)
        return next(iter(matches)) if len(matches) == 1 else None

    def nominal_table_type(item):
        if not item["type"].startswith("struct.") or not item["slot_sites"]:
            return None
        name = item["type"].removeprefix("struct.")
        if type_version(name) is None:
            return None
        exact = 0
        for layout in versions[name]:
            for index, fn in item["slot_sites"]:
                if index < 0 or index >= len(layout["fields"]):
                    return None
                field_type = layout["canonical_field_types"][index]
                while wrapper := re.fullmatch(
                        r"(?:typedef [\w.]+|const|volatile|restrict|type_tag [\w.]+)\((.*)\)",
                        field_type):
                    field_type = wrapper[1]
                if not field_type.startswith("ptr("):
                    return None
                if field_type == "ptr(void)":
                    continue
                prototypes = {entry["canonical_prototype"] for entry in btf_functions[fn]}
                if not any(f"ptr({prototype})" in field_type
                           for prototype in prototypes):
                    return None
                exact += 1
        return name if exact else None

    resolved_table_types, resolved_table_basis = {}, {}
    for table, item in tables.items():
        known = [(index, fn) for index, fn in item["slot_sites"]
                 if btf_functions.get(fn)]
        matches = Counter()
        for index, fn in known:
            candidates = set().union(*(
                btf_slots[(index, f"ptr({entry['canonical_prototype']})")]
                for entry in btf_functions[fn]))
            matches.update(candidates)
        best = max(matches.values(), default=0)
        winners = {name for name, count in matches.items() if count == best}
        nominal = item["type"].removeprefix("struct.")
        winner = (nominal if nominal in winners else
                  next(iter(winners)) if len(winners) == 1 else None)
        sites = item["store_sites"] | item["static_store_sites"]
        field_types = [table_type_from_field(item, site) for site in sites]
        field_type = (field_types[0] if field_types and field_types[0] is not None
                      and all(name == field_types[0] for name in field_types)
                      else None)
        nominal_match = nominal_table_type(item)
        if best and best == len(known):
            chosen = field_type if field_type in winners else nominal_match or winner
            basis = ("callback_and_field" if field_type in winners and chosen == field_type
                     else "callback_slots" if winner and chosen == winner
                     else "nominal_slots" if nominal_match and chosen == nominal_match
                     else None)
        elif not known:
            chosen, basis = field_type, "binding_field"
        else:
            chosen, basis = nominal_match, "nominal_slots"
        resolved_table_types[table] = chosen
        resolved_table_basis[table] = basis if chosen else None

    def ops_interface(table):
        ir_type = tables[table]["type"]
        name = resolved_table_types[table]
        return {"ir_type": ir_type, "btf_type": name,
                "btf_type_basis": resolved_table_basis[table],
                "btf_type_version": type_version(name) if name else None,
                "btf_type_ids": [entry["btf_id"] for entry in versions.get(name, [])]}

    unversioned = sorted(struct for struct in writers if type_version(struct) is None)
    writers = {struct: members for struct, members in writers.items()
               if type_version(struct) is not None}

    def typed_store(table, site, static=False):
        fn, ir_type, index, offset, size = site
        table_type = resolved_table_types[table]
        if not ir_type.startswith("struct.") or table_type is None or \
                index < 0 or offset < 0 or size < 0:
            return None
        struct = ir_type.removeprefix("struct.")
        if type_version(struct) is None:
            return None
        target = f"struct {table_type})"
        matches = {(entry["version"], field[0])
                   for entry in versions.get(struct, [])
                   if entry["size"] == size
                   for field in entry["fields"]
                   if field[2] == offset * 8 and field[1].startswith("ptr(") and
                   target in field[1]}
        if len(matches) != 1:
            return None
        version, field = next(iter(matches))
        return {"object_type": struct, "type_version": version, "field": field}

    # A direct IR store into a uniquely typed BTF field is exact writer
    # evidence even when E2 could not follow an indexed owned-array element.
    p_store_field_writes = set()
    for table, item in tables.items():
        for site in item["store_sites"]:
            target = typed_store(table, site)
            if target:
                fn, struct, field = site[0], target["object_type"], target["field"]
                writes[fn].add(struct)
                fields[struct][field]["writers"].add(fn)
                writers.setdefault(struct, set()).add(fn)
                p_store_field_writes.add((fn, struct, field))

    def callback_field_owner(table):
        """Resolve an opaque direct store using its BTF field and callbacks."""
        item = tables[table]
        table_type = resolved_table_types[table]
        if not table_type or not item["stores"]:
            return None
        first_args = []
        for fn in item["slots"]:
            for entry in btf_functions.get(fn, []):
                signature = json.loads(entry["canonical_prototype"])
                if signature[0] == "fn" and signature[2]:
                    first_args.append(signature[2][0])
        if not first_args:
            return None
        candidates = []
        for struct, members in writers.items():
            if not item["stores"] <= members or not all(
                    arg == f"ptr(struct {struct})" for arg in first_args):
                continue
            layouts = versions[struct]
            if any(any(field[1].startswith("ptr(") and
                       f"struct {table_type})" in field[1]
                       for field in layout["fields"]) for layout in layouts):
                candidates.append(struct)
        return candidates[0] if len(candidates) == 1 else None

    assignments, ambiguous_tables = defaultdict(list), []
    assignment_basis = {}
    for table, item in sorted(tables.items()):
        if not item["stores"] and not item["static_bindings"] and not item["static_store_sites"]:
            ambiguous_tables.append({"table": table,
                                     "reason": "compiler_retention_only" if item["retention_refs"]
                                     else "no_observed_binding"})
            continue
        targets = [typed_store(table, site) for site in item["store_sites"]]
        targets += [typed_store(table, site, static=True)
                    for site in item["static_store_sites"]]
        typed_targets = {target["object_type"] for target in targets if target}
        if len(typed_targets) > 1:
            ambiguous_tables.append({"table": table,
                                     "reason": "multiple_typed_field_targets",
                                     "types": sorted(typed_targets)})
            continue
        if targets and all(targets):
            owner = next(iter(typed_targets))
            assignments[owner].append(table)
            assignment_basis[table] = ("typed_store" if item["store_sites"]
                                       else "typed_initializer")
            continue
        owner = callback_field_owner(table)
        if owner and (not typed_targets or typed_targets == {owner}):
            assignments[owner].append(table)
            assignment_basis[table] = "callback_field_registration"
            continue
        participants = item["slots"] | item["stores"]
        scores = {struct: len(participants & members) + len(item["stores"] & members)
                  for struct, members in writers.items() if participants & members}
        if not scores:
            nominal = item["type"].removeprefix("struct.")
            if (item["type"].startswith("struct.") and
                    resolved_table_types[table] == nominal and
                    nominal_table_type(item) == nominal and
                    not typed_targets and
                    not item["stores"] and not item["static_store_sites"] and
                    item["static_bindings"]):
                assignments[nominal].append(table)
                assignment_basis[table] = "typed_descriptor"
                continue
            ambiguous_tables.append({"table": table, "reason": "no_exact_writer_overlap"})
            continue
        best = max(scores.values())
        winners = [struct for struct, score in scores.items() if score == best]
        if len(winners) != 1:
            ambiguous_tables.append({"table": table, "reason": "tied_writer_overlap",
                                     "types": sorted(winners)})
            continue
        if typed_targets and winners[0] not in typed_targets:
            ambiguous_tables.append({"table": table,
                                     "reason": "conflicting_typed_target",
                                     "types": sorted(typed_targets | {winners[0]})})
            continue
        assignments[winners[0]].append(table)
        assignment_basis[table] = "writer_overlap"

    declarations = {fn for fn, kinds in function_kinds.items()
                    if kinds == {"import"}}
    components = []
    for struct in sorted(set(writers) | set(assignments)):
        writer_set = writers.get(struct, set())
        writer_sources = sorted({sources.get(fn, "<unknown>") for fn in writer_set})
        member_set = set(writer_set)
        for table in assignments[struct]:
            member_set |= tables[table]["slots"] | tables[table]["stores"]
        external_slots = member_set & declarations
        member_set -= declarations
        source_counts = Counter(sources.get(fn, "<unknown>") for fn in writer_set)
        version = type_version(struct)
        accesses = {
            field: {"readers": sorted(access["readers"]),
                    "writers": sorted(access["writers"]),
                    "writer_sources": sorted({sources.get(fn, "<unknown>")
                                              for fn in access["writers"]}),
                    **({"ambiguous_type_writers": sorted(ambiguous_identities[(struct, field)] &
                                                         access["writers"])}
                       if ambiguous_identities[(struct, field)] & access["writers"] else {})}
            for field, access in sorted(fields[struct].items())}
        component = {
            "id": f"struct:{struct}", "object_type": struct,
            "ownership": ("table_only_candidate" if not writer_set else
                          "single_source_candidate" if len(writer_sources) == 1 and
                          writer_sources[0] != "<unknown>" and not any(
                              a.get("ambiguous_type_writers") for a in accesses.values())
                          else "shared_or_unresolved"),
            "writer_sources": source_counts, "owned_type_version": version,
            "writer_functions": sorted(writer_set), "member_functions": sorted(member_set),
            "external_slot_functions": sorted(external_slots),
            "field_accesses": {field: access for field, access in accesses.items()
                               if not re.fullmatch(r"@bit\d+", field)},
            "offset_accesses": {field: access for field, access in accesses.items()
                                if re.fullmatch(r"@bit\d+", field)},
            "ops_tables": [{"symbol": table, **ops_interface(table),
                            "assignment_basis": assignment_basis[table],
                            "slot_functions": sorted(tables[table]["slots"]),
                            "registration_functions": sorted(tables[table]["stores"]),
                            "registration_sites": [
                                {"function": site[0], "ir_target_type": site[1],
                                 "field_index": site[2], "field_offset": site[3],
                                 "target_size": site[4],
                                 "typed_target": typed_store(table, site)}
                                for site in sorted(tables[table]["store_sites"])],
                            "initializer_sites": [
                                {"global": site[0], "ir_target_type": site[1],
                                 "field_index": site[2], "field_offset": site[3],
                                 "target_size": site[4],
                                 "typed_target": typed_store(table, site, static=True)}
                                for site in sorted(tables[table]["static_store_sites"])],
                            "call_argument_users": sorted(tables[table]["call_users"]),
                            "static_bindings": sorted(tables[table]["static_bindings"]),
                            "compiler_retention_references": sorted(tables[table]["retention_refs"])}
                           for table in sorted(assignments[struct])],
        }
        component["read_type_versions"] = {name: type_version(name)
            for name in sorted(set().union(*(reads[fn] for fn in member_set)))}
        component["write_type_versions"] = {name: type_version(name)
            for name in sorted(set().union(*(writes[fn] for fn in member_set)))}
        component["exports"] = [{"symbol": fn, "btf": btf_functions.get(fn, []),
                                  "ir_signature": signatures.get(fn)}
                                 for fn in sorted(member_set)]
        component["imports"] = [{"symbol": fn, "btf": btf_functions.get(fn, []),
                                  "ir_signature": signatures.get(fn)}
                                 for fn in sorted((set().union(*(calls[fn] for fn in member_set))
                                                   | external_slots)
                                                  - member_set)
                                 if fn and not fn.startswith("llvm.")]
        components.append(component)

    memberships = defaultdict(list)
    exported_types = {}
    for component in components:
        exported_types[component["id"]] = {
            item["symbol"]: {entry["prototype"] for entry in item["btf"]}
            for item in component["exports"]}
        for fn in component["member_functions"]:
            memberships[fn].append(component["id"])
    callback_registrations = []
    for (registrar, api, index, callback), occurrences in sorted(callback_sites.items()):
        callback_types = {entry["canonical_prototype"] for entry in btf_functions.get(callback, [])}
        api_types = btf_functions.get(api, [])
        expected = set()
        for entry in api_types:
            signature = json.loads(entry["canonical_prototype"])
            if signature[0] == "fn" and index < len(signature[2]):
                expected.add(signature[2][index])
        matched = sorted(prototype for prototype in callback_types
                         if f"ptr({prototype})" in expected)
        status = ("missing_api_btf" if not api_types else
                  "missing_callback_btf" if not callback_types else
                  "missing_api_argument" if not expected else
                  "ambiguous_api_btf" if len(expected) != 1 else
                  "ambiguous_callback_btf" if len(callback_types) != 1 else
                  "typed" if len(matched) == 1 else "btf_type_mismatch")
        callback_registrations.append({
            "registrar": registrar, "api": api, "argument_index": index,
            "callback": callback, "occurrences": occurrences, "status": status,
            "btf_callback_type": matched[0] if len(matched) == 1 else None,
            "registrar_components": sorted(memberships[registrar]),
            "callback_components": sorted(memberships[callback]),
        })
    cross, unresolved_cross = set(), set()
    for component in components:
        for item in component["imports"]:
            for destination in memberships[item["symbol"]]:
                if destination == component["id"]:
                    continue
                typed = {entry["prototype"] for entry in item["btf"]}
                exported = exported_types[destination][item["symbol"]]
                matched = typed & exported
                if matched:
                    for prototype in matched:
                        cross.add((component["id"], destination, item["symbol"], prototype))
                else:
                    unresolved_cross.add((component["id"], destination, item["symbol"],
                                          "missing_btf_type" if not typed or not exported
                                          else "btf_type_mismatch"))
    with busybox.open() as stream:
        executed = [row["function"] for row in csv.DictReader(stream, delimiter="\t")]
    busybox_rows = [{"function": fn, "components": sorted(memberships[fn])}
                    for fn in executed]
    excluded_offsets = [{"object_type": struct, "bit_offset": int(field[4:]),
                         "btf_sizes_bits": sorted({v["size"] * 8
                                                   for v in versions[struct]}),
                         "readers": sorted(access["readers"]),
                         "writers": sorted(access["writers"])}
                        for (struct, field), access in sorted(out_of_bounds.items())]
    named_offsets = [{"object_type": struct, "bit_offset": int(offset[4:]),
                      "btf_field": field, "readers": sorted(access["readers"]),
                      "writers": sorted(access["writers"])}
                     for (struct, offset, field), access in sorted(resolved_offsets.items())]
    summary = {
        "component_candidates": len(components),
        "fields_with_ambiguous_source_type": sum(
            bool(access.get("ambiguous_type_writers")) for c in components
            for access in {**c["field_accesses"], **c["offset_accesses"]}.values()),
        "single_source_candidates": sum(c["ownership"] == "single_source_candidate"
                                        for c in components),
        "table_only_candidates": sum(c["ownership"] == "table_only_candidate"
                                     for c in components),
        "shared_types_no_single_owner": [c["object_type"] for c in components
                                         if c["ownership"] == "shared_or_unresolved"],
        "unassigned_ops_tables": len(ambiguous_tables),
        "tables_without_binding_evidence": sum(
            item["reason"] in {"no_observed_binding", "compiler_retention_only"}
            for item in ambiguous_tables),
        "tables_with_compiler_retention_only": sum(
            item["reason"] == "compiler_retention_only" for item in ambiguous_tables),
        "assigned_tables_with_direct_store": sum(
            bool(tables[t]["stores"]) for group in assignments.values() for t in group),
        "assigned_tables_with_static_store": sum(
            bool(tables[t]["static_store_sites"])
            for group in assignments.values() for t in group),
        "assigned_tables_with_static_binding": sum(
            bool(tables[t]["static_bindings"]) for group in assignments.values() for t in group),
        "assigned_tables_with_binding_evidence": sum(
            bool(tables[t]["stores"] or tables[t]["static_bindings"])
            for group in assignments.values() for t in group),
        "assigned_tables_with_typed_store_owner": sum(
            assignment_basis[t] == "typed_store"
            for group in assignments.values() for t in group),
        "assigned_tables_with_typed_initializer_owner": sum(
            assignment_basis[t] == "typed_initializer"
            for group in assignments.values() for t in group),
        "assigned_tables_with_callback_field_owner": sum(
            assignment_basis[t] == "callback_field_registration"
            for group in assignments.values() for t in group),
        "assigned_tables_with_typed_descriptor_owner": sum(
            assignment_basis[t] == "typed_descriptor"
            for group in assignments.values() for t in group),
        "assigned_tables_with_btf_type": sum(
            ops_interface(t)["btf_type_version"] is not None
            for group in assignments.values() for t in group),
        "assigned_tables_with_nominal_slot_type": sum(
            resolved_table_basis[t] == "nominal_slots"
            for group in assignments.values() for t in group),
        "unversioned_ir_writer_types": unversioned,
        "out_of_bounds_offset_accesses": len(excluded_offsets),
        "resolved_named_offset_accesses": len(named_offsets),
        "typed_direct_store_field_writes": len(p_store_field_writes),
        "bulk_field_access_records": len(bulk_accesses),
        "bulk_field_access_functions": len({item["function"] for item in bulk_accesses}),
        "typedef_struct_aliases": sum(
            "layout_btf_id" in entry for entries in versions.values() for entry in entries),
        "cross_component_import_edges": len(cross),
        "external_slot_functions": len(set().union(
            *(set(c["external_slot_functions"]) for c in components))),
        "external_slot_component_links": sum(len(c["external_slot_functions"])
                                              for c in components),
        "unresolved_cross_component_import_edges": len(unresolved_cross),
        "callback_registration_sites": sum(
            item["occurrences"] for item in callback_registrations),
        "distinct_callback_registrations": len(callback_registrations),
        "typed_callback_registration_sites": sum(
            item["occurrences"] for item in callback_registrations
            if item["status"] == "typed"),
        "cross_component_callback_registration_sites": sum(
            item["occurrences"] for item in callback_registrations
            if item["status"] == "typed" and
            set(item["registrar_components"]) - set(item["callback_components"]) and
            item["callback_components"]),
        "member_functions_per_component": {c["id"]: len(c["member_functions"])
                                           for c in components},
        "busybox_functions": len(executed),
        "busybox_in_one_or_more_components": sum(bool(row["components"])
                                                   for row in busybox_rows),
        "busybox_in_multiple_components": sum(len(row["components"]) > 1
                                              for row in busybox_rows),
    }
    return {"schema": "ebpfos-component-discovery-10", "source": "pinned linked IR and BTF",
            "limitations": "Exact IR writes identify candidate ownership; alias, lifetime and synchronization remain unproved. Linked LLVM struct names may be folded across source types; a nominal BTF name is not proof of semantic object identity.",
            "type_versions": dict(sorted(versions.items())), "components": components,
            "callback_registrations": callback_registrations,
            "bulk_field_accesses": bulk_accesses,
            "out_of_bounds_offset_accesses": excluded_offsets,
            "resolved_named_offset_accesses": named_offsets,
            "unassigned_ops_tables": ambiguous_tables,
            "cross_component_imports": sorted(cross), "busybox": busybox_rows,
            "unresolved_cross_component_imports": sorted(unresolved_cross),
            "summary": summary}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ownership", type=Path, required=True)
    parser.add_argument("--ops", type=Path, required=True)
    parser.add_argument("--btf", type=Path, required=True)
    parser.add_argument("--elf", type=Path,
                        help="matching ELF image for pointer-array element boundaries")
    parser.add_argument("--bpftool", type=Path, required=True)
    parser.add_argument("--busybox", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    output = generate(args.ownership, args.ops, args.btf, args.bpftool, args.busybox,
                      args.elf)
    payload = (json.dumps(output, sort_keys=True, separators=(",", ":")) + "\n").encode()
    if args.out.suffix == ".gz":
        with args.out.open("wb") as stream:
            with gzip.GzipFile(fileobj=stream, mode="wb", filename="", mtime=0) as zipped:
                zipped.write(payload)
    else:
        args.out.write_bytes(payload)
    print(json.dumps({k: v for k, v in output["summary"].items()
                      if k not in {"member_functions_per_component",
                                   "shared_types_no_single_owner"}}, sort_keys=True))


if __name__ == "__main__":
    main()
