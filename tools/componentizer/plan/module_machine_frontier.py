#!/usr/bin/env python3
"""Report executable module assembly retained by U's linked C closures."""

import argparse
import base64
import csv
from collections import Counter
from pathlib import Path
import re


BRANCH = re.compile(
    r"\.byte\s+0xe9;\s*\.long\s+([A-Za-z_][\w.]*)\s*-\s*\(\.\s*\+\s*4\)"
)


def classify(row):
    assembly = base64.b64decode(row["assembly_b64"]).decode("utf-8", "replace")
    branch = BRANCH.search(assembly)
    if (row["section"] == ".static_call.text" and
            row["symbol"].startswith("__SCT__") and branch and
            ".byte 0x0f, 0xb9, 0xcc" in assembly):
        return "patchable_static_call", branch.group(1)
    return "unclassified", ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with args.input.open(newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))

    fields = ("unit", "section", "symbol", "target", "ir_reference",
              "classification", "form_id")
    classified = []
    with (args.out / "sites.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        for row in rows:
            kind, target = classify(row)
            item = {key: row[key] for key in
                    ("unit", "section", "symbol", "ir_reference", "form_id")}
            item.update(target=target, classification=kind)
            writer.writerow(item)
            classified.append(item)

    counts = Counter(item["classification"] for item in classified)
    direct = [item for item in classified if item["ir_reference"] == "1"]
    summary = [
        f"sites\t{len(classified)}",
        f"units\t{len(set(item['unit'] for item in classified))}",
        f"forms\t{len(set(item['form_id'] for item in classified))}",
        f"direct_ir_reference_sites\t{len(direct)}",
        f"direct_ir_reference_symbols\t{len(set(item['symbol'] for item in direct))}",
        f"patchable_static_call\t{counts['patchable_static_call']}",
        f"unclassified\t{counts['unclassified']}",
    ]
    (args.out / "counts.tsv").write_text("\n".join(summary) + "\n")
    print("\n".join(summary))


if __name__ == "__main__":
    main()
