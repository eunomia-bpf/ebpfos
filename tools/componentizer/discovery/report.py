#!/usr/bin/env python3
"""Render reviewable tables and a short report from a generated manifest."""

import argparse
import csv
import gzip
import json
from pathlib import Path
import statistics


def table(path, header, rows):
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def render(manifest, out):
    out.mkdir(parents=True, exist_ok=True)
    components = manifest["components"]
    summary = manifest["summary"]
    sizes = sorted(len(c["member_functions"]) for c in components)
    assigned = sum(len(c["ops_tables"]) for c in components)
    table(out / "components.tsv",
          ("component", "object_type", "ownership", "version", "writers",
           "members", "ops_tables", "read_types", "write_types", "exact_fields"),
          ((c["id"], c["object_type"], c["ownership"], c["owned_type_version"],
            len(c["writer_functions"]), len(c["member_functions"]),
            len(c["ops_tables"]), len(c["read_type_versions"]),
            len(c["write_type_versions"]), len(c["field_accesses"])) for c in components))
    table(out / "bulk-accesses.tsv",
          ("function", "object_type", "field", "ir_field", "mode", "operation",
           "range_offset", "range_bytes", "field_offset", "field_bytes", "location"),
          ((item[key] for key in ("function", "object_type", "field", "ir_field",
                                  "mode", "operation", "range_offset", "range_bytes",
                                  "field_offset", "field_bytes", "location"))
           for item in manifest.get("bulk_field_accesses", [])))
    table(out / "field-accesses.tsv",
          ("component", "field", "readers", "writers", "writer_sources"),
          ((c["id"], field, ",".join(access["readers"]),
            ",".join(access["writers"]),
            ",".join(access["writer_sources"]) or "<none>")
           for c in components for field, access in c["field_accesses"].items()))
    table(out / "type-ambiguities.tsv", ("component", "field", "ambiguous_writers"),
          ((c["id"], field, ",".join(access["ambiguous_type_writers"]))
           for c in components
           for field, access in {**c["field_accesses"], **c["offset_accesses"]}.items()
           if access.get("ambiguous_type_writers")))
    table(out / "offset-accesses.tsv",
          ("component", "bit_offset", "readers", "writers", "writer_sources"),
          ((c["id"], offset, ",".join(access["readers"]),
            ",".join(access["writers"]),
            ",".join(access["writer_sources"]) or "<none>")
           for c in components for offset, access in c["offset_accesses"].items()))
    table(out / "resolved-offsets.tsv",
          ("object_type", "bit_offset", "btf_field", "readers", "writers"),
          ((row["object_type"], row["bit_offset"], row["btf_field"],
            ",".join(row["readers"]) or "<none>",
            ",".join(row["writers"]) or "<none>")
           for row in manifest["resolved_named_offset_accesses"]))
    table(out / "out-of-bounds-offsets.tsv",
          ("object_type", "bit_offset", "btf_sizes_bits", "readers", "writers"),
          ((row["object_type"], row["bit_offset"],
            ",".join(map(str, row["btf_sizes_bits"])),
            ",".join(row["readers"]) or "<none>", ",".join(row["writers"]) or "<none>")
           for row in manifest["out_of_bounds_offset_accesses"]))
    table(out / "busybox.tsv", ("function", "component_count", "components"),
          ((row["function"], len(row["components"]),
            ",".join(row["components"]) or "<unassigned>")
           for row in manifest["busybox"]))
    table(out / "cross-imports.tsv", ("importer", "exporter", "symbol", "btf_prototype"),
          manifest["cross_component_imports"])
    table(out / "unresolved-imports.tsv", ("importer", "exporter", "symbol", "reason"),
          manifest["unresolved_cross_component_imports"])
    table(out / "external-slots.tsv", ("component", "symbol", "ops_tables"),
          ((c["id"], fn, ",".join(t["symbol"] for t in c["ops_tables"]
                                   if fn in t["slot_functions"]))
           for c in components for fn in c["external_slot_functions"]))
    table(out / "unassigned-ops.tsv", ("table", "reason", "candidate_types"),
          ((item["table"], item["reason"], ",".join(item.get("types", [])) or "<none>")
           for item in manifest["unassigned_ops_tables"]))
    table(out / "callback-registrations.tsv",
          ("registrar", "api", "argument_index", "callback", "occurrences", "status",
           "btf_callback_type", "registrar_components", "callback_components"),
          ((item["registrar"], item["api"], item["argument_index"],
            item["callback"], item["occurrences"], item["status"],
            item["btf_callback_type"] or "<unresolved>",
            ",".join(item["registrar_components"]) or "<unassigned>",
            ",".join(item["callback_components"]) or "<unassigned>")
           for item in manifest["callback_registrations"]))
    table(out / "table-evidence.tsv",
          ("component", "table", "btf_type", "btf_version", "type_basis", "kind", "site"),
          ((c["id"], t["symbol"], t["btf_type"], t["btf_type_version"],
            t["btf_type_basis"], kind, site)
           for c in components for t in c["ops_tables"]
           for kind, sites in (("direct_store", t["registration_functions"]),
                               ("typed_initializer", [s["global"] for s in t["initializer_sites"]]),
                               ("static_binding", t["static_bindings"]),
                               ("compiler_retention_reference", t["compiler_retention_references"]),
                               ("call_argument_reference", t["call_argument_users"]))
           for site in sites))
    table(out / "registration-stores.tsv",
          ("component", "table", "assignment_basis", "function", "ir_target_type",
           "field_index", "field_offset", "target_size", "btf_target_type",
           "btf_target_version", "btf_field"),
          ((c["id"], t["symbol"], t["assignment_basis"], site["function"],
            site["ir_target_type"], site["field_index"], site["field_offset"],
            site["target_size"],
            site["typed_target"]["object_type"] if site["typed_target"] else "<unresolved>",
            site["typed_target"]["type_version"] if site["typed_target"] else "<unresolved>",
            site["typed_target"]["field"] if site["typed_target"] else "<unresolved>")
           for c in components for t in c["ops_tables"]
           for site in t["registration_sites"]))
    table(out / "initializer-stores.tsv",
          ("component", "table", "assignment_basis", "global", "ir_target_type",
           "field_index", "field_offset", "target_size", "btf_target_type",
           "btf_target_version", "btf_field"),
          ((c["id"], t["symbol"], t["assignment_basis"], site["global"],
            site["ir_target_type"], site["field_index"], site["field_offset"],
            site["target_size"],
            site["typed_target"]["object_type"] if site["typed_target"] else "<unresolved>",
            site["typed_target"]["type_version"] if site["typed_target"] else "<unresolved>",
            site["typed_target"]["field"] if site["typed_target"] else "<unresolved>")
           for c in components for t in c["ops_tables"]
           for site in t["initializer_sites"]))
    table(out / "shared-types.tsv",
          ("component", "object_type", "version", "writer_sources", "writers"),
          ((c["id"], c["object_type"], c["owned_type_version"],
            ",".join(sorted(c["writer_sources"])), len(c["writer_functions"]))
           for c in components if c["ownership"] == "shared_or_unresolved"))
    top = sorted(components, key=lambda c: (-len(c["member_functions"]), c["id"]))[:15]
    exact_fields = sum(len(c["field_accesses"]) for c in components)
    offset_accesses = sum(len(c["offset_accesses"]) for c in components)
    multisource_fields = sum(len(access["writer_sources"]) > 1
                             for c in components for access in c["field_accesses"].values())
    shared_tables = sum(item["reason"] == "multiple_typed_field_targets"
                        for item in manifest["unassigned_ops_tables"])
    typed_conflicts = sum(item["reason"] == "conflicting_typed_target"
                          for item in manifest["unassigned_ops_tables"])
    signatures = {entry["btf_id"]: entry
                  for c in components for direction in ("exports", "imports")
                  for item in c[direction] for entry in item["btf"]}
    lines = [
        "# Generated component discovery",
        "",
        "Source: pinned canonical linked IR, matching BTF, E2 field-access",
        f"analysis, P exact ops-table stores, and the {summary['busybox_functions']:,}-function BusyBox trace set.",
        "",
        f"- Versioned candidate components: **{len(components)}**; single-source",
        f"  writer candidates: **{summary['single_source_candidates']}**; shared or",
        f"  unresolved writer types: **{len(summary['shared_types_no_single_owner'])}**;",
        f"  typed table-only candidates: **{summary['table_only_candidates']}**.",
        f"  BTF typedefs name **{summary['typedef_struct_aliases']}** anonymous struct layouts.",
        f"- Functions per component: median **{statistics.median(sizes):g}**;",
        f"  maximum **{max(sizes)}**. Every component's count is in `components.tsv`.",
        f"- Struct fields with exact recorded accesses: **{exact_fields}**;",
        f"  **{multisource_fields}** fields have writers in multiple source files.",
        f"  **{summary.get('fields_with_ambiguous_source_type', 0)}** fields have writers with",
        "  conflicting or layout-mismatched source pointer types (`type-ambiguities.tsv`);",
        "  their field ownership publication selects no owner.",
        f"  **{summary['resolved_named_offset_accesses']}** exact IR offsets resolve to a unique named BTF field,",
        "  including anonymous aggregates and fixed-array element boundaries;",
        "  `resolved-offsets.tsv` records those matches.",
        f"  **{offset_accesses}** exact E2 offsets lack a BTF field name and are listed",
        "  separately in `offset-accesses.tsv`; they remain type-level writer evidence.",
        f"  **{summary['out_of_bounds_offset_accesses']}** offsets exceed their BTF object size;",
        "  `out-of-bounds-offsets.tsv` retains them without claiming field ownership.",
        "  This is the nominal layout size: variable-sized tails and other object",
        "  instances can be valid natively, but the offset alone does not name a field.",
        f"  **{summary['typed_direct_store_field_writes']}** direct ops-table stores resolve to",
        "  exact BTF fields, including indexed struct-array elements.",
        f"  **{summary.get('bulk_field_access_records', 0)}** bulk field-access records across",
        f"  **{summary.get('bulk_field_access_functions', 0)}** functions come from constant-size",
        "  memcpy/memmove/memset ranges with exactly matching pointer bases.",
        "  `bulk-accesses.tsv` records range and field offsets; partial overlaps count",
        "  as field accesses. Unknown lengths and unrelated bases do not establish them.",
        f"- Binding-evidenced ops-table candidates: **{assigned}**; unassigned or tied tables:",
        f"  **{summary['unassigned_ops_tables']}**.",
        f"  Of the bound candidates, **{summary['assigned_tables_with_direct_store']}** have a direct",
        f"  store, **{summary['assigned_tables_with_static_store']}** have an exact typed initializer field,",
        f"  and **{summary['assigned_tables_with_static_binding']}** occur in a global initializer;",
        f"  **{summary['tables_without_binding_evidence']}** table definitions have no observed binding.",
        f"  Of those, **{summary['tables_with_compiler_retention_only']}** have only",
        "  compiler-retention references, not runtime registration evidence.",
        f"  **{summary['assigned_tables_with_btf_type']}** assigned tables have a unique BTF type",
        "  corroborated by callback slots, nominal IR type, or BTF binding fields;",
        "  callback matching resolves C typedef aliases while retaining qualifiers",
        "  and underlying types; object layout versions retain the original BTF names.",
        f"  **{summary['assigned_tables_with_nominal_slot_type']}** use a nominal IR type",
        "  checked against every BTF slot (opaque callbacks require another exact slot);",
        "  the rest remain untyped candidates.",
        f"  **{summary['assigned_tables_with_typed_store_owner']}** table owners follow an exact",
        f"  IR store into a matching BTF field; **{summary['assigned_tables_with_typed_initializer_owner']}**",
        f"  follow a typed initializer field; **{summary['assigned_tables_with_callback_field_owner']}**",
        "  use matching BTF table fields, direct registrar writes and callback object types.",
        f"  **{summary['assigned_tables_with_typed_descriptor_owner']}** are self-typed static descriptors",
        "  with a real initializer binding and no competing typed owner.",
        "  Remaining links use writer overlap.",
        f"  **{summary['external_slot_functions']}** callback symbols are IR declarations",
        f"  across **{summary['external_slot_component_links']}** component links;",
        "  they are imports, not local members or exports (`external-slots.tsv`).",
        f"  **{shared_tables}** tables have multiple typed field targets and no single assignment.",
        f"  **{typed_conflicts}** tables have a typed field target conflicting with writer overlap.",
        f"- BTF-typed cross-component import edges: **{summary['cross_component_import_edges']}**;",
        f"  unresolved type edges: **{summary['unresolved_cross_component_import_edges']}**.",
        f"  **{sum(bool(entry['type_versions']) for entry in signatures.values())}** of",
        f"  **{len(signatures)}** distinct BTF function signatures carry named object",
        "  type versions at their interfaces.",
        f"- Direct callback registration sites: **{summary['callback_registration_sites']}**",
        f"  across **{summary['distinct_callback_registrations']}** distinct registrar/API/argument/callback tuples;",
        f"  BTF-typed: **{summary['typed_callback_registration_sites']}**;",
        f"  typed sites crossing component candidates: **{summary['cross_component_callback_registration_sites']}**.",
        f"- BusyBox functions assigned to at least one candidate: **{summary['busybox_in_one_or_more_components']}/{summary['busybox_functions']}**;",
        f"  assigned to multiple: **{summary['busybox_in_multiple_components']}**;",
        f"  unassigned: **{summary['busybox_functions'] - summary['busybox_in_one_or_more_components']}**.",
        f"- IR writer type names without a unique matching BTF layout: **{len(summary['unversioned_ir_writer_types'])}**;",
        "  excluded from component candidates.",
        "",
        "## Largest candidate components",
        "",
        "| Object type | Member functions | Ops tables | Ownership |",
        "| --- | ---: | ---: | --- |",
    ]
    lines += [f"| `{c['object_type']}` | {len(c['member_functions'])} | "
              f"{len(c['ops_tables'])} | {c['ownership']} |" for c in top]
    lines += [
        "",
        "`manifest.json.gz` holds every BTF struct layout hash, exact field",
        "reader/writer set, component member,",
        "typed export/import, read/write type-version set, associated ops table,",
        "per-signature referenced object type versions,",
        "cross-component import edge and BusyBox assignment. `components.tsv`,",
        "`field-accesses.tsv`, `bulk-accesses.tsv`, `offset-accesses.tsv`, `resolved-offsets.tsv`,",
        "`cross-imports.tsv`, `unresolved-imports.tsv`,",
        "`unassigned-ops.tsv`,",
        "`callback-registrations.tsv`, `shared-types.tsv` and `busybox.tsv`",
        "are generated views.",
        "`field-ownership.tsv` and `FIELD-OWNERSHIP.md` publish field owner candidates",
        "and ambiguity separately for lane U's version-bound field write declarations.",
        "`registration-stores.tsv` and `initializer-stores.tsv` record IR targets",
        "and resolved BTF fields.",
        "`table-evidence.tsv` separates direct stores and static bindings from",
        "compiler-retention and call-argument references. The latter",
        "are not treated as registration functions or component members.",
        "Cross-component binding requires",
        "a matching BTF function prototype; unresolved edges are kept separate.",
        "BTF field types include callback signatures, enum values, and integer bit",
        "offsets and widths in layout hashes;",
        "parameter names do not affect a callable type.",
        "Inline child struct layouts contribute to their container's version;",
        "pointers to named types retain separate pointee versions.",
        "",
        "Exact IR writes and typed table placements are candidate component evidence.",
        "Linked LLVM struct names can be folded across source types. A matching",
        "nominal BTF layout does not prove the accessed object's semantic type.",
        "Neither proves exclusive ownership, lifetime, synchronization or safe",
        "replacement. Table-only descriptors have no recorded runtime field writer.",
        "Ambiguous types remain explicitly shared. This inventory makes no",
        "compiled execution claim.",
        "",
    ]
    (out / "REPORT.md").write_text("\n".join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    contents = (gzip.open(args.manifest, "rt") if args.manifest.suffix == ".gz"
                else args.manifest.open())
    with contents as stream:
        render(json.load(stream), args.out)


if __name__ == "__main__":
    main()
