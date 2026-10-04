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
           "members", "ops_tables", "read_types", "write_types"),
          ((c["id"], c["object_type"], c["ownership"], c["owned_type_version"],
            len(c["writer_functions"]), len(c["member_functions"]),
            len(c["ops_tables"]), len(c["read_type_versions"]),
            len(c["write_type_versions"])) for c in components))
    table(out / "busybox.tsv", ("function", "component_count", "components"),
          ((row["function"], len(row["components"]), ",".join(row["components"]))
           for row in manifest["busybox"]))
    table(out / "cross-imports.tsv", ("importer", "exporter", "symbol", "btf_prototype"),
          manifest["cross_component_imports"])
    table(out / "unresolved-imports.tsv", ("importer", "exporter", "symbol", "reason"),
          manifest["unresolved_cross_component_imports"])
    table(out / "shared-types.tsv",
          ("component", "object_type", "version", "writer_sources", "writers"),
          ((c["id"], c["object_type"], c["owned_type_version"],
            ",".join(sorted(c["writer_sources"])), len(c["writer_functions"]))
           for c in components if c["ownership"] == "shared_or_unresolved"))
    top = sorted(components, key=lambda c: (-len(c["member_functions"]), c["id"]))[:15]
    lines = [
        "# Generated component discovery",
        "",
        "Source: pinned canonical linked IR, matching BTF, E2 exact field-access",
        f"analysis, P ops-table inventory, and the {summary['busybox_functions']:,}-function BusyBox trace set.",
        "",
        f"- Versioned candidate components: **{len(components)}**; single-source",
        f"  writer candidates: **{summary['single_source_candidates']}**; shared or",
        f"  unresolved types: **{len(summary['shared_types_no_single_owner'])}**.",
        f"- Functions per component: median **{statistics.median(sizes):g}**;",
        f"  maximum **{max(sizes)}**. Every component's count is in `components.tsv`.",
        f"- Associated ops tables: **{assigned}**; unassigned or tied tables:",
        f"  **{summary['unassigned_ops_tables']}**.",
        f"- BTF-typed cross-component import edges: **{summary['cross_component_import_edges']}**;",
        f"  unresolved type edges: **{summary['unresolved_cross_component_import_edges']}**.",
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
        "`manifest.json.gz` holds every BTF struct layout hash, component member,",
        "typed export/import, read/write type-version set, associated ops table,",
        "cross-component import edge and BusyBox assignment. `components.tsv`,",
        "`cross-imports.tsv`, `unresolved-imports.tsv`, `shared-types.tsv` and",
        "`busybox.tsv` are generated views. Cross-component binding requires",
        "a matching BTF function prototype; unresolved edges are kept separate.",
        "BTF field types include callback signatures and enum values in layout hashes;",
        "parameter names do not affect a callable type.",
        "Inline child struct layouts contribute to their container's version;",
        "pointers to named types retain separate pointee versions.",
        "",
        "Exact IR writes are candidate ownership evidence. A single source file,",
        "table-slot overlap or BTF type match does not prove exclusive ownership,",
        "lifetime, synchronization, or safe replacement. Ambiguous types remain",
        "explicitly shared. No compiled execution is claimed by this inventory.",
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
