#!/usr/bin/env python3
"""Compare typedef pointer members of already-matched direct pointee layouts."""

import argparse
import collections
import csv
from pathlib import Path
import re
import subprocess


MEMBER = re.compile(r"^\s*([A-Za-z_]\w*)\s*\*\s+([A-Za-z_]\w*)\s*;", re.M)
BUILTIN = {"void", "char", "short", "int", "long", "float", "double"}


def pahole(obj, name):
    result = subprocess.run(["pahole", "-C", name, str(obj)],
                            capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layouts", type=Path, required=True)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    counts = collections.Counter()
    rows = []
    with args.layouts.open(newline="") as stream:
        layouts = list(csv.DictReader(stream, delimiter="\t"))
    for row in layouts:
        if row["status"] != "aggregate_layout_match":
            continue
        consumer = args.build / row["consumer"].removesuffix(".c")
        provider = args.build / row["provider"].removesuffix(".c")
        consumer = consumer.with_suffix(".o")
        provider = provider.with_suffix(".o")
        left = pahole(consumer, row["pointee"])
        right = pahole(provider, row["pointee"])
        left_members = {(alias, member) for alias, member in MEMBER.findall(left)
                        if alias not in BUILTIN}
        right_members = {(alias, member) for alias, member in MEMBER.findall(right)
                         if alias not in BUILTIN}
        for alias, member in sorted(left_members | right_members):
            consumer_type = pahole(consumer, alias)
            provider_type = pahole(provider, alias)
            if (alias, member) not in left_members or (alias, member) not in right_members:
                status = "member_mismatch"
            elif not consumer_type or not provider_type:
                status = "typedef_missing"
            elif not consumer_type.startswith("typedef ") or not provider_type.startswith("typedef "):
                status = "not_typedef"
            elif consumer_type != provider_type:
                status = "typedef_mismatch"
            else:
                status = "typedef_match"
            counts[status] += 1
            rows.append({key: row[key] for key in
                         ("consumer", "provider", "callee", "pointee")} |
                        {"member": member, "alias": alias, "status": status,
                         "consumer_type": consumer_type,
                         "provider_type": provider_type})
    fields = ("consumer", "provider", "callee", "pointee", "member", "alias",
              "status", "consumer_type", "provider_type")
    with (args.out / "typedef-member-checks.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"occurrences={len(rows)} " + " ".join(
        f"{status}={count}" for status, count in sorted(counts.items())))


if __name__ == "__main__":
    main()
