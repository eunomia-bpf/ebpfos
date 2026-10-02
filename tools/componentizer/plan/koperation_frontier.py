#!/usr/bin/env python3
"""Inventory machine-operation forms in same-build transitive provider IR."""
import argparse
import base64
import collections
import concurrent.futures
import csv
import os
import pathlib
import subprocess

from koperation_generate import operation
from x86_ir_round import family, lowering


KEY = ("kind", "asm_or_intrinsic_b64", "constraints_b64", "signature_b64",
       "side_effect", "call_kind")
TABLE = ("id", "kind", "family", "asm_or_intrinsic_b64", "constraints_b64",
         "signature_b64", "side_effect", "call_kind", "sites", "sources",
         "components", "lowering")


def scan(row, plugin, provider_root, out):
    source = pathlib.Path(row["source"])
    target = out / "raw" / pathlib.Path(row["ir"]).relative_to(provider_root)
    target.parent.mkdir(parents=True, exist_ok=True)
    forms = target.with_suffix(".forms.tsv")
    log_path = target.with_suffix(".inventory.log")
    with log_path.open("w") as log:
        run = subprocess.run(
            ["opt", "-load-pass-plugin=" + str(plugin),
             "-passes=p-x86-inventory", "-disable-output", row["ir"]],
            env={**os.environ, "P_X86_RECORD": str(forms)},
            stdout=log, stderr=subprocess.STDOUT)
    if run.returncode:
        raise RuntimeError(f"inventory failed for {row['ir']}: {log_path}")
    with forms.open() as stream:
        return source.as_posix(), list(csv.reader(stream, delimiter="\t"))


def decoded(value):
    return base64.b64decode(value).decode(errors="replace")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--providers", type=pathlib.Path, required=True)
    parser.add_argument("--baseline", type=pathlib.Path, required=True)
    parser.add_argument("--plugin", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with args.providers.open() as stream:
        providers = [row for row in csv.DictReader(stream, delimiter="\t")
                     if row["status"] == "compiled"]
    with args.baseline.open() as stream:
        baseline = list(csv.DictReader(stream, delimiter="\t"))
    known = {tuple(row[column] for column in KEY): row for row in baseline}
    forms = collections.defaultdict(lambda: {"sites": 0, "providers": set()})
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        provider_root = args.providers.resolve().parent / "providers"
        for source, records in pool.map(lambda row: scan(row, args.plugin.resolve(),
                                                         provider_root, out),
                                        providers):
            for record in records:
                if len(record) != 7:
                    raise ValueError(f"malformed inventory record from {source}: {record}")
                kind, form, constraints, signature, _, side_effect, call_kind = record
                if kind == "module_asm":
                    continue
                key = kind, form, constraints, signature, side_effect, call_kind
                forms[key]["sites"] += 1
                forms[key]["providers"].add(source)
    merged = baseline[:]
    classes = collections.defaultdict(lambda: [0, 0, set()])
    with (out / "frontier-forms.tsv").open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow((*KEY, "family", "lowering", "semantic_class", "status", "baseline",
                         "sites", "provider_units"))
        for key, counts in sorted(forms.items()):
            kind, form, constraints, signature, side_effect, call_kind = key
            text = decoded(form)
            rule = lowering(kind, text, decoded(constraints), decoded(signature),
                            call_kind, side_effect)
            row = dict(zip(TABLE, (str(len(merged) + 1), kind, family(kind, text),
                                   form, constraints, signature, side_effect, call_kind,
                                   str(counts["sites"]), str(len(counts["providers"])),
                                   "0", rule)))
            semantic, status = operation(row)
            is_known = key in known
            if not is_known:
                merged.append(row)
            writer.writerow((*key, row["family"], rule, semantic, status,
                             "yes" if is_known else "no", counts["sites"],
                             len(counts["providers"])))
            group = classes[(semantic, status, is_known)]
            group[0] += 1
            group[1] += counts["sites"]
            group[2].update(counts["providers"])
    with (out / "merged-asm-table.tsv").open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=TABLE, delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(merged)
    with (out / "classes.tsv").open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("semantic_class", "status", "baseline", "distinct_forms",
                         "sites", "provider_units"))
        for (semantic, status, is_known), (distinct, sites, units) in sorted(classes.items()):
            writer.writerow((semantic, status, "yes" if is_known else "no",
                             distinct, sites, len(units)))
    print(f"providers={len(providers)} callsites={sum(x['sites'] for x in forms.values())} "
          f"distinct_forms={len(forms)} new_forms={len(merged) - len(baseline)}")


if __name__ == "__main__":
    main()
