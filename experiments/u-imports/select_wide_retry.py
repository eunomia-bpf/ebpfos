#!/usr/bin/env python3
"""Select verifier-admitted wide ABI retries for a full cut cohort load."""
import argparse
import csv
from pathlib import Path


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--retry", type=Path, required=True)
    parser.add_argument("--retry-load", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    base = rows(args.base / "coverage.tsv")
    base_bindings = {}
    if (args.base / "bindings.tsv").exists():
        base_bindings = {row["id"]: Path(row["object"]) for row in
                         rows(args.base / "bindings.tsv")}
    retry = {row["id"]: row for row in rows(args.retry / "coverage.tsv")}
    admitted = {row["id"] for row in rows(args.retry_load)
                if row["verified"] == "pass"}
    args.out.mkdir(parents=True, exist_ok=True)
    selected = 0
    chosen = []
    with (args.out / "bindings.tsv").open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("id", "function", "choice", "object"))
        for row in base:
            use_retry = (row["id"] in admitted and row["id"] in retry and
                         retry[row["id"]]["bpf_codegen"] == "pass")
            choice = retry[row["id"]] if use_retry else row
            chosen.append(choice)
            if choice["bpf_codegen"] != "pass":
                continue
            obj = ((args.retry / "objects" / (row["id"] + ".o"))
                   if use_retry else base_bindings.get(
                       row["id"], args.base / "objects" / (row["id"] + ".o")))
            obj = obj.resolve()
            if not obj.exists():
                raise FileNotFoundError(obj)
            writer.writerow((row["id"], row["function"],
                             "wide_retry" if use_retry else "base", obj))
            selected += use_retry
    with (args.out / "coverage.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, base[0].keys(), delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(chosen)
    print(f"compiled={sum(row['bpf_codegen'] == 'pass' for row in chosen)} "
          f"wide_retries={selected}")


if __name__ == "__main__":
    main()
