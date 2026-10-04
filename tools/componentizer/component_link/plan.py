#!/usr/bin/env python3
"""Join the M3 discovery manifest with a cut census; resolve typed imports.

This is a static link plan, not an ownership proof or verifier admission.
"""
import argparse
from collections import defaultdict
import csv
import gzip
import json
from pathlib import Path


def versions(component):
    result = {}
    for key in ("read_type_versions", "write_type_versions"):
        for name, value in component.get(key, {}).items():
            if name in result and result[name] != value:
                raise ValueError(f"conflicting type version: {name}")
            result[name] = value
    return result


def interface_versions(entries):
    if any("type_versions" not in entry for entry in entries):
        raise ValueError("missing interface type versions")
    candidates = {tuple(sorted(entry["type_versions"].items())) for entry in entries}
    if len(candidates) != 1:
        raise ValueError("ambiguous interface type versions")
    result = dict(next(iter(candidates)))
    if any(version is None for version in result.values()):
        raise ValueError("unknown interface type version")
    return result


def binding(importer, item, exporter):
    matches = [e for e in exporter["exports"] if e["symbol"] == item["symbol"]]
    if len(matches) != 1:
        raise ValueError("missing or ambiguous export")
    imported = {e["prototype"] for e in item["btf"]}
    exported = {e["prototype"] for e in matches[0]["btf"]}
    if len(imported) != 1 or imported != exported:
        raise ValueError("missing, ambiguous or mismatched BTF function type")
    import_types = interface_versions(item["btf"])
    export_types = interface_versions(matches[0]["btf"])
    if import_types != export_types:
        raise ValueError("interface type version mismatch")
    left, right = versions(importer), versions(exporter)
    shared = left.keys() & right.keys()
    for name in sorted(shared):
        if not left[name] or left[name] != right[name]:
            raise ValueError(f"shared type version mismatch or unknown: {name}")
    return {"importer": importer["id"], "exporter": exporter["id"],
            "symbol": item["symbol"], "btf_prototype": next(iter(imported)),
            "interface_type_versions": import_types,
            "shared_type_versions": {name: left[name] for name in sorted(shared)}}


def load_order(dependencies):
    """Dependency-first SCC order. Cycles require stubs before any patching."""
    visited, active, low, numbers, stack, groups = set(), set(), {}, {}, [], []

    def visit(node):
        numbers[node] = low[node] = len(numbers)
        stack.append(node)
        active.add(node)
        visited.add(node)
        for other in sorted(dependencies[node]):
            if other not in visited:
                visit(other)
                low[node] = min(low[node], low[other])
            elif other in active:
                low[node] = min(low[node], numbers[other])
        if low[node] == numbers[node]:
            group = []
            while True:
                other = stack.pop()
                active.remove(other)
                group.append(other)
                if other == node:
                    break
            members = sorted(group)
            groups.append({"components": members, "stubs_first": len(members) > 1 or
                           node in dependencies[node]})
    for node in sorted(dependencies):
        if node not in visited:
            visit(node)
    return groups


def plan(manifest, coverage):
    components = {c["id"]: c for c in manifest["components"]}
    owners = defaultdict(set)
    for component in components.values():
        for member in component["member_functions"]:
            owners[member].add(component["id"])
    cohort = {r["function"]: r for r in coverage}
    groups, ambiguous, unassigned = defaultdict(list), {}, []
    for symbol, row in sorted(cohort.items()):
        candidates = sorted(owners[symbol])
        if len(candidates) > 1:
            ambiguous[symbol] = candidates
        elif not candidates:
            unassigned.append(symbol)
        else:
            groups[candidates[0]].append(symbol)
    bindings, refused, native = [], [], []
    dependencies = {name: set() for name in components}
    for ident in sorted(components):
        component = components[ident]
        for item in component["imports"]:
            candidates = sorted(owners[item["symbol"]])
            if not candidates:
                native.append({"importer": ident, "symbol": item["symbol"],
                               "kind": "native_candidate_requires_counted_U_binding"})
                continue
            if len(candidates) != 1:
                refused.append({"importer": ident, "symbol": item["symbol"],
                                "reason": "ambiguous_export_owner", "candidates": candidates})
                continue
            try:
                record = binding(component, item, components[candidates[0]])
            except ValueError as error:
                refused.append({"importer": ident, "symbol": item["symbol"],
                                "reason": str(error)})
                continue
            bindings.append(record)
            if candidates[0] != ident:
                dependencies[ident].add(candidates[0])
    importers = {name: sorted({b["importer"] for b in bindings if b["exporter"] == name})
                 for name in components}
    return {"schema": "ebpfos-component-link-plan-1", "scope": "static diagnostic",
            "components": [{"id": ident, "selected_cohort_members": sorted(members),
                            "all_members": components[ident]["member_functions"],
                            "ownership": components[ident]["ownership"],
                            "per_function_compiled": sum(cohort[f]["bpf_codegen"] == "pass" for f in members),
                            "per_function_admitted": sum(cohort[f]["verified"] == "pass" for f in members)}
                           for ident, members in sorted(groups.items())],
            "ambiguous_members": ambiguous, "unassigned_members": unassigned,
            "bindings": bindings, "refused_bindings": refused,
            "native_candidates": native, "dependency_order": load_order(dependencies),
            "replacement_importers": importers,
            "summary": {"cohort": len(cohort), "uniquely_assigned": sum(map(len, groups.values())),
                        "ambiguous": len(ambiguous), "unassigned": len(unassigned),
                        "selected_component_candidates": len(groups),
                        "per_function_compiled": sum(r["bpf_codegen"] == "pass" for r in coverage),
                        "per_function_admitted": sum(r["verified"] == "pass" for r in coverage)}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--coverage", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with (gzip.open(args.manifest, "rt") if args.manifest.suffix == ".gz" else
          args.manifest.open()) as stream:
        manifest = json.load(stream)
    with args.coverage.open() as stream:
        coverage = list(csv.DictReader(stream, delimiter="\t"))
    result = plan(manifest, coverage)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result["summary"], sort_keys=True))


if __name__ == "__main__":
    main()
