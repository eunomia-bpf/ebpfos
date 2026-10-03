#!/usr/bin/env python3
"""Apply exact-form lowering rules while retaining the input table's other rows."""

import argparse
import base64
import csv
import json


FIELDS = ("kind", "asm_or_intrinsic_b64", "constraints_b64", "signature_b64",
          "side_effect", "call_kind")


def form_key(row):
    return tuple(row[field] for field in FIELDS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--table", required=True)
    parser.add_argument("--rules", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    rules = {}
    for rule in json.load(open(args.rules)):
        encoded = dict(rule)
        for field in ("asm_or_intrinsic_b64", "constraints_b64", "signature_b64"):
            encoded[field] = base64.b64encode(rule[field.removesuffix("_b64")].encode()).decode()
        rules[form_key(encoded)] = rule["lowering"]
    with open(args.table) as source:
        reader = csv.DictReader(source, delimiter="\t")
        fields = reader.fieldnames
        rows = list(reader)
    for row in rows:
        replacement = rules.get(form_key(row))
        if replacement and row["lowering"] == "unmapped":
            row["lowering"] = replacement
    with open(args.output, "w") as output:
        writer = csv.DictWriter(output, fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
