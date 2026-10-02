#!/usr/bin/env python3
"""Compare direct type targets named by matched callback typedefs."""

import argparse
import collections
import csv
import hashlib
from pathlib import Path
import re
import subprocess


CALLBACK = re.compile(r"typedef\s+(.+?)\s+\([A-Za-z_]\w*\)\((.*)\);")
NAMED = re.compile(r"\b(struct|union|enum)\s+([A-Za-z_]\w*)")
BUILTIN = {"void", "char", "short", "int", "long", "signed", "unsigned",
           "float", "double", "_Bool"}


def dump(obj, name, dest):
    result = subprocess.run(["pahole", "-C", name, str(obj)],
                            capture_output=True, text=True)
    dest.write_text(result.stdout + result.stderr)
    return result.stdout.strip() if result.returncode == 0 else ""


def targets(declaration):
    match = CALLBACK.fullmatch(declaration)
    if not match:
        return []
    ret, args = match.groups()
    found = {(kind, name, 1) for kind, name in NAMED.findall(ret + " " + args)}
    if not NAMED.search(ret):
        words = re.findall(r"[A-Za-z_]\w*", ret)
        if len(words) == 1 and words[0] not in BUILTIN:
            found.add(("typedef", words[0], 1))
    return sorted(found)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--members", type=Path, required=True)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    dumps = args.out / "dumps"
    dumps.mkdir(parents=True, exist_ok=True)
    rows = []
    counts = collections.Counter()
    with args.members.open(newline="") as stream:
        members = list(csv.DictReader(stream, delimiter="\t"))
    for member in members:
        if member["status"] != "typedef_match":
            continue
        consumer = (args.build / member["consumer"].removesuffix(".c")).with_suffix(".o")
        provider = (args.build / member["provider"].removesuffix(".c")).with_suffix(".o")
        pending = targets(member["consumer_type"])
        seen = set()
        while pending:
            kind, name, depth = pending.pop(0)
            if (kind, name) in seen:
                continue
            seen.add((kind, name))
            tag = "__".join((member["consumer"].replace("/", "_"),
                             member["provider"].replace("/", "_"),
                             member["callee"], member["alias"], name))
            left = dump(consumer, name, dumps / f"{tag}.consumer.txt")
            right = dump(provider, name, dumps / f"{tag}.provider.txt")
            if not left or not right:
                status = "definition_missing"
            elif left != right:
                status = "definition_mismatch"
            else:
                status = "definition_match"
            counts[status] += 1
            rows.append({key: member[key] for key in
                         ("consumer", "provider", "callee", "pointee", "member", "alias")} |
                        {"kind": kind, "target": name, "depth": depth, "status": status,
                         "consumer_sha256": hashlib.sha256(left.encode()).hexdigest() if left else "",
                         "provider_sha256": hashlib.sha256(right.encode()).hexdigest() if right else ""})
            if kind == "typedef" and status == "definition_match" and depth < 2:
                for nested_kind, nested_name in NAMED.findall(left):
                    pending.append((nested_kind, nested_name, depth + 1))
    fields = ("consumer", "provider", "callee", "pointee", "member", "alias",
              "kind", "target", "depth", "status", "consumer_sha256", "provider_sha256")
    with (args.out / "callback-target-checks.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"targets={len(rows)} " + " ".join(
        f"{status}={count}" for status, count in sorted(counts.items())))


if __name__ == "__main__":
    main()
