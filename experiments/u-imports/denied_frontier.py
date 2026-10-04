#!/usr/bin/env python3
"""Select exact-image source bodies for denied cut imports, per root."""

import argparse
import csv
from collections import Counter
from pathlib import Path
import re


DENIED = re.compile(r"calling kernel function (\S+) is not allowed")


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coverage", type=Path, required=True)
    parser.add_argument("--decisions", type=Path, required=True)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--previous-targets", type=Path,
                        help="previous per-root fallback targets for the next guest-feedback round")
    parser.add_argument("--functions-out", type=Path, required=True)
    parser.add_argument("--targets-out", type=Path, required=True)
    args = parser.parse_args()

    selected = {row["id"]: row for row in rows(args.coverage)}
    inventory = {row["id"]: row for row in rows(args.inventory)}
    names = Counter(row["function"] for row in inventory.values())
    previous = {}
    if args.previous_targets:
        for row in rows(args.previous_targets):
            previous.setdefault(row["id"], set()).add(row["callee"])
    targets = {}
    skipped = Counter()
    for row in rows(args.decisions):
        if row["cluster"] != "native_kfunc_permission":
            continue
        match = DENIED.search(row["terminal_message"])
        if not match:
            skipped["diagnostic_missing_symbol"] += 1
            continue
        ident, callee = row["id"], match.group(1)
        if ident not in selected or selected[ident]["bpf_codegen"] != "pass":
            skipped["caller_not_compiled"] += 1
        elif ident not in inventory or inventory[ident]["function"] != selected[ident]["function"]:
            raise ValueError(f"cut root {ident} does not match linked IR inventory")
        elif names[callee] != 1:
            skipped["source_missing_or_ambiguous"] += 1
        elif callee in previous.get(ident, ()):
            skipped["already_attempted"] += 1
        else:
            targets[ident] = (selected[ident]["function"],
                              previous.get(ident, set()) | {callee})

    args.functions_out.write_text("".join(name + "\n" for name in sorted(
        {name for name, _ in targets.values()})))
    args.targets_out.write_text("id\tcallee\n" + "".join(
        f"{ident}\t{callee}\n"
        for ident in sorted(targets, key=int)
        for callee in sorted(targets[ident][1])))
    print(f"roots={len(targets)} skipped={dict(skipped)}")


if __name__ == "__main__":
    main()
