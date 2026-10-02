#!/usr/bin/env python3
"""Compare direct aggregate pointee layouts in same-build object DWARF."""

import argparse
import csv
from pathlib import Path
import re
import subprocess


POINTER = re.compile(r"\b([A-Za-z_]\w*)\s*\*")


def dump(pahole, obj, name, out):
    result = subprocess.run([pahole, "-C", name, str(obj)],
                            capture_output=True, text=True)
    out.write_text(result.stdout + result.stderr)
    if result.returncode or not re.search(rf"\b(?:struct|union) {re.escape(name)} \{{",
                                          result.stdout):
        return None
    return result.stdout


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
                        status = "nonaggregate_or_missing_layout"
                    else:
                        status = ("aggregate_layout_match" if left == right else
                                  "aggregate_layout_mismatch")
                counts[status] = counts.get(status, 0) + 1
                writer.writerow(dict(consumer=consumer, provider=provider,
                                     callee=callee, pointee=pointee, status=status))
    summary = [f"pairs\t{len(pairs)}", f"pointer_types\t{sum(counts.values())}"]
    summary += [f"{status}\t{count}" for status, count in sorted(counts.items())]
    (args.out / "counts.tsv").write_text("\n".join(summary) + "\n")
    print("\n".join(summary))


if __name__ == "__main__":
    main()
