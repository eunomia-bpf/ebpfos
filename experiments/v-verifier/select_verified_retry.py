#!/usr/bin/env python3
"""Select only same-image, stock-verifier-admitted compiler retry objects."""

import argparse
import csv
from pathlib import Path


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--retry", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    baseline = rows(args.base / "coverage.tsv")
    bindings = {row["id"]: row for row in rows(args.base / "bindings.tsv")}
    retry = {row["id"]: row for row in rows(args.retry / "coverage.tsv")}
    args.out.mkdir(parents=True, exist_ok=True)
    selected = []
    with (args.out / "bindings.tsv").open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("id", "function", "choice", "object"))
        for row in baseline:
            if row["bpf_codegen"] != "pass":
                continue
            previous = bindings[row["id"]]
            replacement = retry.get(row["id"])
            use_retry = (replacement is not None and
                         replacement["function"] == row["function"] and
                         replacement["bpf_codegen"] == "pass" and
                         replacement["verified"] == "pass")
            object_path = ((args.retry / "objects" / (row["id"] + ".o"))
                           if use_retry else Path(previous["object"]))
            object_path = object_path.resolve()
            if not object_path.is_file():
                raise FileNotFoundError(object_path)
            writer.writerow((row["id"], row["function"],
                             "verified_retry" if use_retry else previous["choice"],
                             object_path))
            if use_retry:
                selected.append(row["id"])
    with (args.out / "coverage.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, baseline[0].keys(), delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(baseline)
    print(f"compiled={len(bindings)} selected={len(selected)} ids={','.join(selected)}")


if __name__ == "__main__":
    main()
