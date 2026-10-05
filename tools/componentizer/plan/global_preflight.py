#!/usr/bin/env python3
"""Compare saved preflight tables and report their recorded KOperation metadata."""
import argparse
import base64
import collections
import csv
import hashlib
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "whole_kernel"))
from preflight import blocked_functions


def table_rules(path):
    with path.open() as stream:
        return {(row["kind"], row["asm_or_intrinsic_b64"], row["constraints_b64"],
                 row["signature_b64"], row["side_effect"], row["call_kind"]):
                row for row in csv.DictReader(stream, delimiter="\t")}


def recorded_operations(path, rules):
    """Join saved classifier reports by the supplied table's form IDs."""
    if path is None:
        return {}
    with path.open() as stream:
        rows = {row["form_id"]: row for row in csv.DictReader(stream, delimiter="\t")}
    return {key: rows[row["id"]] for key, row in rules.items() if row["id"] in rows}


def first_forms(functions, forms, rules, reason_ids):
    names = {row["function"]: int(row["id"]) for row in functions}
    first = {}
    with forms.open() as stream:
        for kind, asm, constraints, signature, name, side_effect, call_kind in csv.reader(
                stream, delimiter="\t"):
            ident = names.get(name)
            if (kind == "module_asm" or (kind == "asm" and not asm) or
                    ident not in reason_ids or ident in first):
                continue
            key = kind, asm, constraints, signature, side_effect, call_kind
            if rules.get(key, {}).get("lowering", "unmapped") == "unmapped":
                first[ident] = key
    return first


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--census", type=pathlib.Path, required=True)
    parser.add_argument("--legacy-table", type=pathlib.Path, required=True)
    parser.add_argument("--strict-table", type=pathlib.Path, required=True)
    parser.add_argument("--recorded-koperations", type=pathlib.Path,
                        help="saved candidates.tsv with form_id, semantic_class and status; IDs refer to --strict-table")
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rules = table_rules(args.strict_table)
    operations = recorded_operations(args.recorded_koperations, rules)
    ranked = collections.defaultdict(lambda: [0, 0, 0])
    totals = collections.Counter()
    with (args.census / "modules.tsv").open() as stream:
        module_units = [row["module"].removesuffix(".o").replace("/", "__")
                        for row in csv.DictReader(stream, delimiter="\t")]
    units = [args.census / name for name in sorted(["vmlinux", *module_units])]
    with (args.out / "units.tsv").open("w") as stream, \
            (args.out / "released-functions.tsv").open("w") as released_stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("unit", "functions", "legacy_direct", "legacy_closure",
                         "strict_direct", "strict_closure", "strict_only", "legacy_only"))
        released = csv.writer(released_stream, delimiter="\t", lineterminator="\n")
        released.writerow(("unit", "id", "function", "reason_function"))
        for unit in units:
            inventory = unit / "inventory/functions.tsv"
            forms = unit / "whole-forms.tsv"
            if not inventory.exists() or not forms.exists():
                raise FileNotFoundError(f"missing canonical LTO inventory in {unit}")
            with inventory.open() as file:
                functions = list(csv.DictReader(file, delimiter="\t"))
            with forms.open() as file, args.legacy_table.open() as table:
                legacy, legacy_direct = blocked_functions(functions, file, table)
            with forms.open() as file, args.strict_table.open() as table:
                strict, strict_direct = blocked_functions(functions, file, table)
            legacy_ids, strict_ids = set(legacy), set(strict)
            by_id = {int(row["id"]): row for row in functions}
            for ident in sorted(legacy_ids - strict_ids):
                reason, _ = legacy[ident]
                released.writerow((unit.name, ident, by_id[ident]["function"],
                                   by_id[reason]["function"]))
            counts = (unit.name, len(functions), legacy_direct, len(legacy),
                      strict_direct, len(strict), len(strict_ids - legacy_ids),
                      len(legacy_ids - strict_ids))
            writer.writerow(counts)
            for label, number in zip(("functions", "legacy_direct", "legacy_closure",
                                      "strict_direct", "strict_closure", "strict_only",
                                      "legacy_only"), counts[1:]):
                totals[label] += number
            weights = collections.Counter(reason for reason, _ in strict.values())
            new_weights = collections.Counter(strict[ident][0]
                                              for ident in strict_ids - legacy_ids)
            first = first_forms(functions, forms, rules, weights)
            for ident, key in first.items():
                ranked[key][0] += 1
                ranked[key][1] += weights[ident]
                ranked[key][2] += new_weights[ident]
    with (args.out / "top-forms.tsv").open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("form_sha256", "direct_functions", "affected_closures",
                         "strict_only_closures", "family", "semantic_class", "status",
                         "signature", "asm_excerpt"))
        for key, counts in sorted(ranked.items(), key=lambda item: -item[1][1])[:40]:
            kind, asm_b64, constraints_b64, signature_b64, _, _ = key
            asm = base64.b64decode(asm_b64).decode(errors="replace")
            signature = base64.b64decode(signature_b64).decode(errors="replace")
            recorded = operations.get(key, rules.get(key, {}))
            category = rules.get(key, {}).get("family", "not_recorded")
            semantic = recorded.get("semantic_class", "not_recorded")
            status = recorded.get("status", "not_recorded")
            digest = hashlib.sha256("\t".join(key).encode()).hexdigest()[:16]
            writer.writerow((digest, *counts, category, semantic, status,
                             signature, " ".join(asm.split())[:100]))
    print(" ".join(f"{name}={number}" for name, number in totals.items()))


if __name__ == "__main__":
    main()
