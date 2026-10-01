#!/usr/bin/env python3
"""Compare static must-held sides with observed lockdep locksets per site."""
import argparse
import collections
import csv
import pathlib

from scale_report import write_tsv


def categories(text):
    return set() if text in {"none", "-"} else set(text.split(",")) - {"unknown"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("static", type=pathlib.Path)
    parser.add_argument("dynamic", type=pathlib.Path)
    parser.add_argument("output_dir", type=pathlib.Path)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    observed = {}
    with args.dynamic.open() as source:
        for row in csv.DictReader(source, delimiter="\t"):
            key = (row["module"], row["function"], row["struct"], row["field"],
                   row["direction"], row["source_line"])
            observed[key] = row
    rows = []
    with args.static.open() as source:
        for row in csv.DictReader(source, delimiter="\t"):
            key = (pathlib.Path(row["module"]).name, row["function"],
                   row["struct"], row["field"], row["direction"],
                   row["location"].split(":")[-1])
            dynamic = observed.get(key)
            static_sides = categories(row["lock_object_side"])
            dynamic_sides = categories(dynamic["must_lock_sides"]) if dynamic else set()
            match = static_sides & dynamic_sides
            static_only = static_sides - dynamic_sides if dynamic else set()
            dynamic_only = dynamic_sides - static_sides if dynamic else set()
            state = ("unobserved" if not dynamic else
                     "agreement" if match and not static_only and not dynamic_only else
                     "mixed" if match else
                     "static-only" if static_only and not dynamic_only else
                     "dynamic-only" if dynamic_only and not static_only else "no-lock-evidence")
            rows.append((row["object"], row["module"], row["function"], row["struct"],
                         row["field"], row["direction"], row["location"],
                         row["transaction_family"], row["static_must"],
                         row["lock_object_side"], dynamic["executions"] if dynamic else 0,
                         dynamic["must_lock_classes"] if dynamic else "-",
                         dynamic["must_lock_sides"] if dynamic else "none",
                         dynamic["lock_instances"] if dynamic else 0,
                         dynamic.get("same_object_lock_executions", 0) if dynamic else 0,
                         dynamic.get("must_same_object_lock_classes", "-") if dynamic else "-",
                         dynamic["rcu_read_executions"] if dynamic else 0,
                         dynamic["irq_disabled_executions"] if dynamic else 0,
                         dynamic["preempt_disabled_executions"] if dynamic else 0,
                         ",".join(sorted(match)) or "none",
                         ",".join(sorted(static_only)) or "none",
                         ",".join(sorted(dynamic_only)) or "none", state))
    header = ("object", "module", "function", "struct", "field", "direction",
              "location", "transaction_family", "static_must", "static_sides",
              "dynamic_executions", "dynamic_must_classes", "dynamic_must_sides",
              "dynamic_lock_instances", "same_object_lock_executions",
              "must_same_object_lock_classes", "rcu_executions", "irq_off_executions",
              "preempt_off_executions", "agreement_sides", "static_only_sides",
              "dynamic_only_sides", "comparison")
    write_tsv(args.output_dir / "crossings.tsv", header, rows)
    summary = collections.Counter((row[0], row[7], row[-1]) for row in rows)
    write_tsv(args.output_dir / "families.tsv",
              ("object", "transaction_family", "comparison", "crossing_rows"),
              ((*key, count) for key, count in sorted(summary.items())))
    totals = collections.Counter(row[-1] for row in rows)
    print(f"{len(rows)} crossing rows; comparison={dict(totals)}")


if __name__ == "__main__":
    main()
