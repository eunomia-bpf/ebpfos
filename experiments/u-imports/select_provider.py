#!/usr/bin/env python3
"""Select a reverified provider binding or the prior native-cut object."""

import argparse
import csv
import json
from pathlib import Path


def rows(path):
    with (path / "coverage.tsv").open(newline="") as stream:
        return {row["function"]: row for row in csv.DictReader(stream, delimiter="\t")}


def prior_bindings(path):
    table = path / "bindings.tsv"
    if not table.exists():
        return {}
    with table.open(newline="") as stream:
        return {row["function"]: row for row in
                csv.DictReader(stream, delimiter="\t")}


def write_table(path, fields, data):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--provider", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--candidate-label", default="provider",
                        help="variant label for the reverified candidate")
    parser.add_argument("--binding-table", type=Path, action="append", default=[],
                        help="prior split binding table for the next dependency round")
    parser.add_argument("--next-functions", type=Path,
                        help="write roots importing newly admitted providers")
    args = parser.parse_args()
    if args.candidate_label == "native":
        parser.error("candidate label must differ from native")
    if args.next_functions and not args.binding_table:
        parser.error("--next-functions requires --binding-table")
    base_input = json.loads((args.base / "inputs.json").read_text())
    provider_input = json.loads((args.provider / "inputs.json").read_text())
    for key in ("ir", "image", "link_unit"):
        if base_input[key] != provider_input[key]:
            parser.error(f"{key} differs between cut rounds")
    base = rows(args.base)
    provider = rows(args.provider)
    prior = prior_bindings(args.base)
    if not provider or not set(provider) <= set(base) or any(
            base[name]["id"] != provider[name]["id"] for name in provider):
        parser.error("provider round has unknown functions or mismatched IDs")
    chosen = []
    decisions = []
    for name in sorted(base, key=lambda name: int(base[name]["id"])):
        old, new = base[name], provider.get(name)
        use_candidate = False
        if new is None:
            row = old
        elif new["verified"] == "pass":
            row, use_candidate = new, True
        elif old["bpf_codegen"] != "pass" and new["bpf_codegen"] == "pass":
            row, use_candidate = new, True
        else:
            row = old
        source = (args.candidate_label if use_candidate else
                  prior.get(name, {}).get("variant", "native"))
        chosen.append(row)
        decisions.append({"id": row["id"], "function": name,
                          "variant": source,
                          "bpf_codegen": row["bpf_codegen"],
                          "verified": row["verified"],
                          "native_call_sites": row["native_calls"],
                          "compiled_exports": row.get("compiled_exports", "0") or "0",
                          "object": ((str(args.provider.resolve() / "objects" /
                                          (row["id"] + ".o")) if use_candidate
                                      else prior.get(name, {}).get("object") or
                                      str(args.base.resolve() / "objects" /
                                          (row["id"] + ".o")))
                                     if row["bpf_codegen"] == "pass" else "")})
    args.out.mkdir(parents=True, exist_ok=True)
    fields = list(next(iter(provider.values())))
    write_table(args.out / "coverage.tsv", fields, chosen)
    write_table(args.out / "bindings.tsv", list(decisions[0]), decisions)
    (args.out / "inputs.json").write_text(json.dumps(base_input, indent=2) + "\n")
    frontier = set()
    if args.next_functions:
        newly_admitted = {name for name in provider
                          if base[name]["verified"] != "pass" and
                          provider[name]["verified"] == "pass"}
        roots = {row["id"]: row["function"] for row in chosen}
        for table in args.binding_table:
            with table.open(newline="") as stream:
                for binding in csv.DictReader(stream, delimiter="\t"):
                    if (binding["callee"] in newly_admitted and
                            binding["binding"] in
                            ("native_candidate", "compiled_missing_btf") and
                            binding["id"] in roots):
                        frontier.add(roots[binding["id"]])
        args.next_functions.write_text("".join(name + "\n" for name in
                                               sorted(frontier)))
    print(f"functions={len(chosen)} bpf={sum(row['bpf_codegen'] == 'pass' for row in chosen)} "
          f"verified={sum(row['verified'] == 'pass' for row in chosen)} "
          f"candidate_variant={sum(row['variant'] == args.candidate_label for row in decisions)} "
          f"reevaluated={len(provider)} next_roots={len(frontier)}")


if __name__ == "__main__":
    main()
