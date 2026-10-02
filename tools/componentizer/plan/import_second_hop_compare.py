#!/usr/bin/env python3
"""Compare the next named pointer targets of matching one-hop import layouts."""

import argparse
import collections
import csv
from pathlib import Path

from import_layout_compare import NESTED_POINTER, dump


def object_path(build, source):
    return build / (source.removesuffix(".c") + ".o")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nested-report", type=Path, required=True)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--pahole", default="pahole")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    dumps = args.out / "dumps"
    dumps.mkdir(exist_ok=True)
    with args.nested_report.open(newline="") as stream:
        roots = [row for row in csv.DictReader(stream, delimiter="\t")
                 if row["status"] == "layout_match"]
    fields = ("consumer", "provider", "callee", "pointee", "parent",
              "target", "status")
    counts = collections.Counter()
    with (args.out / "second-hop-checks.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        for root in roots:
            consumer, provider = root["consumer"], root["provider"]
            prefix = "__".join(value.replace("/", "_") for value in
                               (consumer, provider, root["callee"],
                                root["pointee"], root["target"]))
            left_obj, right_obj = (object_path(args.build, source) for source in
                                   (consumer, provider))
            left = dump(args.pahole, left_obj, root["target"],
                        dumps / f"{prefix}.consumer.txt")
            right = dump(args.pahole, right_obj, root["target"],
                         dumps / f"{prefix}.provider.txt")
            if left is None or left != right:
                raise ValueError(f"one-hop report changed for {prefix}")
            for target in sorted(set(NESTED_POINTER.findall(left))):
                tag = f"{prefix}__{target}"
                child_left = dump(args.pahole, left_obj, target,
                                  dumps / f"{tag}.consumer.txt")
                child_right = dump(args.pahole, right_obj, target,
                                   dumps / f"{tag}.provider.txt")
                if child_left is None and child_right is None:
                    status = "both_layouts_missing"
                elif child_left is None:
                    status = "consumer_layout_missing"
                elif child_right is None:
                    status = "provider_layout_missing"
                else:
                    status = ("layout_match" if child_left == child_right else
                              "layout_mismatch")
                counts[status] += 1
                writer.writerow(dict(consumer=consumer, provider=provider,
                                     callee=root["callee"], pointee=root["pointee"],
                                     parent=root["target"], target=target,
                                     status=status))
    lines = [f"one_hop_matched_roots\t{len(roots)}"]
    lines += [f"{status}\t{count}" for status, count in sorted(counts.items())]
    (args.out / "counts.tsv").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
