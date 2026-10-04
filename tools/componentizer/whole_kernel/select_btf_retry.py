#!/usr/bin/env python3
"""Select a dead-entry retry only when it resolves an external BTF load failure.

Run the ordinary census first. Use ``list`` to make the retry's function file,
then rerun those functions with --prune-dead-entry against the same image.
``select`` assembles the admitted objects and a full coverage table. Neither
variant bypasses the stock guest verifier.
"""

import argparse
import csv
import json
from pathlib import Path
import shutil

from run import FIELDS


def coverage(folder):
    with (folder / "coverage.tsv").open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def source_ir(folder, inputs):
    origin = folder / "indirect-origin.json"
    return json.loads(origin.read_text())["ir"] if origin.exists() else inputs["ir"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("list", "select"))
    parser.add_argument("baseline", type=Path)
    parser.add_argument("other", type=Path,
                        help="function file for list; retry run for select")
    parser.add_argument("out", nargs="?", type=Path,
                        help="merged output directory for select")
    args = parser.parse_args()
    baseline = coverage(args.baseline)
    eligible = [row for row in baseline
                if row["first_failure"] == "unresolved_external_btf"]
    if args.action == "list":
        if args.out is not None:
            parser.error("list takes only a function file")
        args.other.write_text("".join(row["function"] + "\n" for row in eligible))
        print(f"external_btf_retries={len(eligible)}")
        return
    if args.out is None:
        parser.error("select needs an output directory")
    retry_dir = args.other
    original = json.loads((args.baseline / "inputs.json").read_text())
    retried = json.loads((retry_dir / "inputs.json").read_text())
    if source_ir(args.baseline, original) != source_ir(retry_dir, retried):
        parser.error("retry source ir differs from baseline")
    for key in ("image", "link_unit", "revision", "f_revision"):
        if original.get(key) != retried.get(key):
            parser.error(f"retry {key} differs from baseline")
    if not retried.get("prune_dead_entry", retried.get("dead_symbol_prune", False)):
        parser.error("retry did not use --prune-dead-entry")
    retry = {row["id"]: row for row in coverage(retry_dir)}
    out = args.out
    (out / "objects").mkdir(parents=True, exist_ok=True)
    selected = []
    choices = []
    for row in baseline:
        alternate = retry.get(row["id"])
        if alternate and alternate["function"] != row["function"]:
            parser.error(f"retry id {row['id']} names a different function")
        use_retry = (row["first_failure"] == "unresolved_external_btf" and
                     alternate is not None and alternate["verified"] == "pass")
        chosen = alternate if use_retry else row
        source = retry_dir if use_retry else args.baseline
        if chosen["bpf_codegen"] == "pass":
            shutil.copy2(source / "objects" / (row["id"] + ".o"),
                         out / "objects" / (row["id"] + ".o"))
        selected.append(chosen)
        if use_retry:
            choices.append((row["id"], row["function"], "pruned"))
    with (out / "coverage.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(selected)
    with (out / "selected.tsv").open("w") as stream:
        stream.write("id\tfunction\tvariant\n")
        for fields in choices:
            stream.write("\t".join(fields) + "\n")
    (out / "inputs.json").write_text(json.dumps({"baseline": str(args.baseline),
                                                  "retry": str(retry_dir),
                                                  "image": original["image"]},
                                                 indent=2) + "\n")
    print(f"functions={len(selected)} bpf={sum(r['bpf_codegen'] == 'pass' for r in selected)} "
          f"verified={sum(r['verified'] == 'pass' for r in selected)} "
          f"btf_retries_selected={len(choices)}")


if __name__ == "__main__":
    main()
