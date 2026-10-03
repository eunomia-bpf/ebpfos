#!/usr/bin/env python3
"""Retry pointer-access failures with a newer generic entry-root pass."""

import argparse
import csv
import json
from pathlib import Path
import shutil


FAILURES = {"verifier_pointer_type", "verifier_invalid_access"}


def read_coverage(folder):
    with (folder / "coverage.tsv").open(newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        return reader.fieldnames, list(reader)


def ordinary_inputs(folder):
    data = json.loads((folder / "inputs.json").read_text())
    if "revision" in data:
        return folder, data
    return ordinary_inputs(Path(data.get("current", data.get("baseline"))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("list", "select"))
    parser.add_argument("current", type=Path)
    parser.add_argument("other", type=Path)
    parser.add_argument("out", nargs="?", type=Path)
    args = parser.parse_args()
    fields, current = read_coverage(args.current)
    eligible = [row for row in current if row["first_failure"] in FAILURES]
    if args.action == "list":
        if args.out is not None:
            parser.error("list takes only a function file")
        args.other.write_text("".join(row["function"] + "\n" for row in eligible))
        print(f"root_retries={len(eligible)}")
        return
    if args.out is None:
        parser.error("select needs an output directory")

    ordinary_path, ordinary = ordinary_inputs(args.current)
    retried = json.loads((args.other / "inputs.json").read_text())
    for key in ("ir", "image", "revision", "f_revision", "link_unit",
                "kop_ids_sha256"):
        if ordinary.get(key) != retried.get(key):
            parser.error(f"retry {key} differs from ordinary census")
    if ordinary["checked_output_root_revision"] == retried["checked_output_root_revision"]:
        parser.error("retry did not change the entry-root pass")
    if (ordinary_path / "machine-table.tsv").read_bytes() != \
            (args.other / "machine-table.tsv").read_bytes():
        parser.error("retry uses a different machine table")

    retry_fields, retry_rows = read_coverage(args.other)
    if retry_fields != fields:
        parser.error("coverage columns differ")
    retries = {row["id"]: row for row in retry_rows}
    if len(retries) != len(retry_rows):
        parser.error("duplicate retry id")
    output = args.out
    objects = output / "objects"
    objects.mkdir(parents=True, exist_ok=True)
    merged = []
    selected = []
    for row in current:
        alternate = retries.get(row["id"])
        if alternate and alternate["function"] != row["function"]:
            parser.error(f"retry id {row['id']} names a different function")
        use_retry = (row["first_failure"] in FAILURES and alternate is not None
                     and alternate["bpf_codegen"] == "pass"
                     and alternate["verified"] == "pass")
        chosen = alternate if use_retry else row
        if chosen["bpf_codegen"] == "pass":
            source = args.other if use_retry else args.current
            shutil.copy2(source / "objects" / (row["id"] + ".o"),
                         objects / (row["id"] + ".o"))
        merged.append(chosen)
        if use_retry:
            selected.append((row["id"], row["function"]))
    with (output / "coverage.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(merged)
    with (output / "selected.tsv").open("w") as stream:
        stream.write("id\tfunction\n")
        for ident, name in selected:
            stream.write(f"{ident}\t{name}\n")
    (output / "inputs.json").write_text(json.dumps({
        "current": str(args.current), "retry": str(args.other),
        "image": ordinary["image"]}, indent=2) + "\n")
    print(f"functions={len(merged)} "
          f"bpf={sum(row['bpf_codegen'] == 'pass' for row in merged)} "
          f"verified={sum(row['verified'] == 'pass' for row in merged)} "
          f"root_retries_selected={len(selected)}")


if __name__ == "__main__":
    main()
