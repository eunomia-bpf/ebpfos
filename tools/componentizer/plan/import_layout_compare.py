#!/usr/bin/env python3
"""Compare direct aggregate pointee layouts in same-build object DWARF."""

import argparse
import csv
from pathlib import Path
import re
import subprocess


POINTER = re.compile(r"\b([A-Za-z_]\w*)\s*\*")
NESTED_POINTER = re.compile(r"\b(?:struct|union)\s+([A-Za-z_]\w*)\s*\*")
SCALAR_WORDS = {"unsigned", "signed", "char", "short", "int", "long", "_Bool",
                "float", "double"}


def dump(pahole, obj, name, out):
    result = subprocess.run([pahole, "-C", name, str(obj)],
                            capture_output=True, text=True)
    out.write_text(result.stdout + result.stderr)
    if result.returncode or not re.search(rf"\b(?:struct|union) {re.escape(name)} \{{",
                                          result.stdout):
        return None
    return result.stdout


def scalar_typedef(pahole, obj, name, out):
    seen = set()
    chain = []
    while name not in seen:
        seen.add(name)
        result = subprocess.run([pahole, "-C", name, str(obj)],
                                capture_output=True, text=True)
        (out.parent / f"{out.name}.{name}.txt").write_text(result.stdout + result.stderr)
        match = re.fullmatch(rf"typedef\s+(.+?)\s+{re.escape(name)};",
                             result.stdout.strip()) if result.returncode == 0 else None
        if not match:
            return None
        target = match[1]
        chain.append((name, target))
        if target.split() and all(word in SCALAR_WORDS for word in target.split()):
            return chain
        if not re.fullmatch(r"[A-Za-z_]\w*", target):
            return None
        name = target
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prototypes", type=Path, required=True)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--pahole", default="pahole")
    args = parser.parse_args()
    with args.prototypes.open(newline="") as stream:
        pairs = list(csv.DictReader(stream, delimiter="\t"))
    args.out.mkdir(parents=True, exist_ok=True)
    dumps = args.out / "dumps"
    dumps.mkdir(exist_ok=True)
    fields = ("consumer", "provider", "callee", "pointee", "status")
    counts = {}
    nested_counts = {}
    nested_rows = []
    with (args.out / "import-layout-checks.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        for pair in pairs:
            if pair["status"] != "c_prototype_match":
                continue
            consumer, provider, callee = (pair[key] for key in
                                          ("consumer", "provider", "callee"))
            consumer_obj = args.build / (consumer.removesuffix(".c") + ".o")
            provider_obj = args.build / (provider.removesuffix(".c") + ".o")
            for pointee in sorted(set(POINTER.findall(pair["consumer_c"]))):
                if pointee == "void":
                    status = "void_pointee"
                else:
                    tag = f"{consumer.replace('/', '_')}__{provider.replace('/', '_')}__{callee}__{pointee}"
                    left = dump(args.pahole, consumer_obj, pointee,
                                dumps / f"{tag}.consumer.txt")
                    right = dump(args.pahole, provider_obj, pointee,
                                 dumps / f"{tag}.provider.txt")
                    if left is None or right is None:
                        consumer_scalar = scalar_typedef(args.pahole, consumer_obj, pointee,
                                                         dumps / f"{tag}.consumer.typedef")
                        provider_scalar = scalar_typedef(args.pahole, provider_obj, pointee,
                                                         dumps / f"{tag}.provider.typedef")
                        if consumer_scalar and provider_scalar:
                            status = ("scalar_typedef_match" if consumer_scalar == provider_scalar
                                      else "scalar_typedef_mismatch")
                        else:
                            status = "nonaggregate_or_missing_layout"
                    else:
                        status = ("aggregate_layout_match" if left == right else
                                  "aggregate_layout_mismatch")
                        for target in sorted(set(NESTED_POINTER.findall(left)) |
                                             set(NESTED_POINTER.findall(right))):
                            nested_tag = f"{tag}__{target}"
                            consumer_target = dump(args.pahole, consumer_obj, target,
                                                   dumps / f"{nested_tag}.consumer.txt")
                            provider_target = dump(args.pahole, provider_obj, target,
                                                   dumps / f"{nested_tag}.provider.txt")
                            if consumer_target is None and provider_target is None:
                                nested_status = "both_layouts_missing"
                            elif consumer_target is None:
                                nested_status = "consumer_layout_missing"
                            elif provider_target is None:
                                nested_status = "provider_layout_missing"
                            else:
                                nested_status = ("layout_match" if consumer_target == provider_target
                                                 else "layout_mismatch")
                            nested_counts[nested_status] = nested_counts.get(nested_status, 0) + 1
                            nested_rows.append((consumer, provider, callee, pointee,
                                                target, nested_status))
                counts[status] = counts.get(status, 0) + 1
                writer.writerow(dict(consumer=consumer, provider=provider,
                                     callee=callee, pointee=pointee, status=status))
    with (args.out / "nested-layout-checks.tsv").open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("consumer", "provider", "callee", "pointee", "target", "status"))
        writer.writerows(nested_rows)
    summary = [f"pairs\t{len(pairs)}", f"pointer_types\t{sum(counts.values())}"]
    summary += [f"{status}\t{count}" for status, count in sorted(counts.items())]
    summary += [f"nested_{status}\t{count}" for status, count in sorted(nested_counts.items())]
    (args.out / "counts.tsv").write_text("\n".join(summary) + "\n")
    print("\n".join(summary))


if __name__ == "__main__":
    main()
