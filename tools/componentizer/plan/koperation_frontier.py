"""Report C++ provider inventories against saved lowering/operation metadata."""
import argparse
import collections
import concurrent.futures
import csv
import os
import pathlib
import subprocess


KEY = ("kind", "asm_or_intrinsic_b64", "constraints_b64", "signature_b64",
       "side_effect", "call_kind")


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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--providers", type=pathlib.Path, required=True)
    parser.add_argument("--baseline", type=pathlib.Path, required=True)
    parser.add_argument("--recorded-koperations", type=pathlib.Path,
                        help="saved candidates.tsv metadata; form IDs refer to --baseline")
    parser.add_argument("--plugin", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args(argv)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    # Reusing a legacy report directory must not leave its generated policy
    # table beside the new diagnostic output.
    (out / "merged-asm-table.tsv").unlink(missing_ok=True)
    with args.providers.open() as stream:
        providers = [row for row in csv.DictReader(stream, delimiter="\t")
                     if row["status"] == "compiled"]
    known = table_rules(args.baseline)
    operations = recorded_operations(args.recorded_koperations, known)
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
    classes = collections.defaultdict(lambda: [0, 0, set()])
    with (out / "frontier-forms.tsv").open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow((*KEY, "family", "lowering", "semantic_class", "status", "baseline",
                         "sites", "provider_units"))
        for key, counts in sorted(forms.items()):
            row = known.get(key, {})
            metadata = operations.get(key, row)
            rule = row.get("lowering", "not_recorded")
            category = row.get("family", "not_recorded")
            semantic = metadata.get("semantic_class", "not_recorded")
            status = metadata.get("status", "not_recorded")
            is_known = key in known
            writer.writerow((*key, category, rule, semantic, status,
                             "yes" if is_known else "no", counts["sites"],
                             len(counts["providers"])))
            group = classes[(semantic, status, is_known)]
            group[0] += 1
            group[1] += counts["sites"]
            group[2].update(counts["providers"])
    with (out / "classes.tsv").open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("semantic_class", "status", "baseline", "distinct_forms",
                         "sites", "provider_units"))
        for (semantic, status, is_known), (distinct, sites, units) in sorted(classes.items()):
            writer.writerow((semantic, status, "yes" if is_known else "no",
                             distinct, sites, len(units)))
    print(f"providers={len(providers)} callsites={sum(x['sites'] for x in forms.values())} "
          f"distinct_forms={len(forms)} new_forms={sum(key not in known for key in forms)}")
