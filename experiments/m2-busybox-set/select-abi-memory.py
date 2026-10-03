#!/usr/bin/env python3
"""Retry unsupported memory intrinsics with a newer generic arena ABI pass."""

import argparse
import csv
import json
from pathlib import Path
import shutil


def coverage(folder):
    with (folder / "coverage.tsv").open(newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        return reader.fieldnames, list(reader)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("list", "select"))
    parser.add_argument("current", type=Path)
    parser.add_argument("other", type=Path)
    parser.add_argument("out", nargs="?", type=Path)
    args = parser.parse_args()
    fields, current = coverage(args.current)
    eligible = [row for row in current if row["first_failure"] == "builtin_memcpy"]
    if args.action == "list":
        if args.out is not None:
            parser.error("list takes only a function file")
        args.other.write_text("".join(row["function"] + "\n" for row in eligible))
        print(f"memory_retries={len(eligible)}")
        return
    if args.out is None:
        parser.error("select needs an output directory")

    prior = json.loads((args.current / "inputs.json").read_text())
    ordinary_path = Path(prior.get("baseline", args.current))
    ordinary = json.loads((ordinary_path / "inputs.json").read_text())
    retried = json.loads((args.other / "inputs.json").read_text())
    for key in ("ir", "image", "revision", "f_revision", "link_unit",
                "kop_ids_sha256", "checked_output_root_revision"):
        if ordinary.get(key) != retried.get(key):
            parser.error(f"retry {key} differs from ordinary census")
    if (ordinary_path / "machine-table.tsv").read_bytes() != \
            (args.other / "machine-table.tsv").read_bytes():
        parser.error("retry uses a different machine table")
    if retried.get("abi_revision", retried["revision"]) == \
            ordinary.get("abi_revision", ordinary["revision"]):
        parser.error("retry did not change the arena ABI pass")

    retry_fields, retry_rows = coverage(args.other)
    if retry_fields != fields:
        parser.error("coverage columns differ")
    retries = {row["id"]: row for row in retry_rows}
    if len(retries) != len(retry_rows):
        parser.error("duplicate retry id")
    output = args.out
    objects = output / "objects"
    objects.mkdir(parents=True, exist_ok=True)
    selected = []
    merged = []
    for row in current:
        alternate = retries.get(row["id"])
        if alternate and alternate["function"] != row["function"]:
            parser.error(f"retry id {row['id']} names a different function")
        use_retry = (row["first_failure"] == "builtin_memcpy" and
                     alternate is not None and alternate["bpf_codegen"] == "pass")
        chosen = alternate if use_retry else row
        source = args.other if use_retry else args.current
        if chosen["bpf_codegen"] == "pass":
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
          f"memory_retries_selected={len(selected)}")


if __name__ == "__main__":
    main()
