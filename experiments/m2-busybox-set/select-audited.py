#!/usr/bin/env python3
"""Accumulate canonical cut progress without replacing a source body by a probe."""

import argparse
import csv
import json
import os
from pathlib import Path
import subprocess

from canonical import LANE, digest, selection


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def inputs(folder):
    data = json.loads((folder / "inputs.json").read_text())
    if "baseline" in data:
        return inputs(Path(data["baseline"]))
    origin = folder / "indirect-origin.json"
    if origin.exists():
        data["ir"] = json.loads(origin.read_text())["ir"]
    return data


def rank(row, audit):
    status = audit.get(row["id"], {}).get("status", "unclassified")
    admitted = row["verified"] == "pass" and status != "no_syscall_entry"
    return (2 if admitted and status == "source_body" else int(admitted),
            int(row["bpf_codegen"] == "pass"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--base-audit", type=Path, required=True)
    parser.add_argument("--candidate-audit", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    manifest, names = selection()
    tables = [rows(folder / "coverage.tsv") for folder in (args.base, args.candidate)]
    for folder, table in zip((args.base, args.candidate), tables):
        data = inputs(folder)
        if digest(Path(data["image"])) != manifest["image_sha256"] or \
                digest(Path(data["ir"])) != manifest["ir_sha256"]:
            raise SystemExit(f"candidate uses a different cohort: {folder}")
        if len(table) != len(names) or {row["function"] for row in table} != set(names):
            raise SystemExit(f"candidate is not the full canonical table: {folder}")
    candidate = {row["id"]: row for row in tables[1]}
    audits = [{row["id"]: row for row in rows(path)}
              for path in (args.base_audit, args.candidate_audit)]
    prior = {row["id"]: row for row in rows(args.base / "bindings.tsv")}
    objects = args.out / "objects"
    objects.mkdir(parents=True, exist_ok=True)
    selected, bindings, changes = [], [], []
    refreshed = 0
    for old in tables[0]:
        new = candidate[old["id"]]
        if old["function"] != new["function"]:
            raise SystemExit(f"function ID differs: {old['id']}")
        improved = rank(new, audits[1]) > rank(old, audits[0])
        refresh_failure = old["bpf_codegen"] != "pass" and new["bpf_codegen"] != "pass"
        use_new = improved or refresh_failure
        chosen = dict(new if use_new else old)
        if improved:
            changes.append(chosen["function"])
        elif refresh_failure:
            refreshed += 1
        if chosen["verified"] == "pass" and \
                (audits[1] if use_new else audits[0]).get(chosen["id"], {}).get("status") == "no_syscall_entry":
            chosen.update(verified="fail", guest_load="fail", first_failure="no_loadable_program")
        selected.append(chosen)
        target = ""
        if chosen["bpf_codegen"] == "pass":
            source = (args.candidate / "objects" / (chosen["id"] + ".o")
                      if use_new else Path(prior[chosen["id"]]["object"]))
            target = (objects / (chosen["id"] + ".o")).resolve()
            os.link(source.resolve(), target)
        bindings.append({"id": chosen["id"], "function": chosen["function"],
                         "variant": "candidate" if use_new else prior.get(chosen["id"], {}).get("variant", "prior"),
                         "bpf_codegen": chosen["bpf_codegen"], "verified": chosen["verified"],
                         "native_call_sites": chosen["native_calls"],
                         "compiled_exports": chosen.get("compiled_exports", "0") or "0",
                         "object": str(target)})
    for filename, table in (("coverage.tsv", selected), ("bindings.tsv", bindings)):
        with (args.out / filename).open("w") as stream:
            writer = csv.DictWriter(stream, table[0].keys(), delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(table)
    selected_inputs = inputs(args.base)
    selected_inputs.update(selection_base=str(args.base.resolve()),
                           selection_candidate=str(args.candidate.resolve()),
                           candidate_inputs=inputs(args.candidate))
    (args.out / "inputs.json").write_text(json.dumps(selected_inputs, indent=2) + "\n")
    subprocess.run(["python3", str(LANE / "audit-source-bodies.py"),
                    "--coverage", str(args.out / "coverage.tsv"),
                    "--objects", str(objects), "--output", str(args.out / "source-bodies.tsv")], check=True)
    print(f"compiled={sum(row['bpf_codegen'] == 'pass' for row in selected)} "
          f"admitted={sum(row['verified'] == 'pass' for row in selected)} "
          f"selected_gains={len(changes)} refreshed_failures={refreshed} functions={','.join(changes)}")


if __name__ == "__main__":
    main()
