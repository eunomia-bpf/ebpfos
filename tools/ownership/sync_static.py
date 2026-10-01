#!/usr/bin/env python3
"""Compute conservative direct-callee lock summaries for E2 crossing sites."""
import argparse
import collections
import csv
import pathlib

from scale_report import OBJECTS, write_tsv


def names(text):
    return set() if text == "-" else set(text.split(","))


def show(values):
    return ",".join(sorted(values)) or "-"


def raw_records(directory):
    sites = collections.defaultdict(list)
    callers = collections.defaultdict(list)
    functions = {}
    for path in directory.glob("*.tsv"):
        for line in path.read_text().splitlines():
            p = line.split("\t")
            if len(p) < 4 or p[0] != "E2IR":
                continue
            pieces = pathlib.Path(p[2]).parts
            if "source" not in pieces:
                continue
            module = "/".join(pieces[pieces.index("source") + 1:])
            if p[1] == "mustlock" and len(p) == 9:
                key = (module, p[3], p[4], p[5], p[6], p[7])
                sites[key].append(names(p[8]))
            elif p[1] == "callmust" and len(p) == 7:
                callers[(module, p[4])].append((p[3], names(p[6])))
            elif p[1] == "function" and len(p) == 6:
                functions[(module, p[3])] = (p[4] == "local" and p[5] == "direct-only")
    return sites, callers, functions


def entry_summaries(callers, functions):
    entry = collections.defaultdict(set)
    for _ in range(len(functions) + 1):
        changed = False
        for key, direct_only in functions.items():
            if not direct_only or key not in callers:
                continue
            module = key[0]
            contexts = [held | entry[(module, caller)]
                        for caller, held in callers[key]]
            common = set.intersection(*contexts)
            if common != entry[key]:
                entry[key] = common
                changed = True
        if not changed:
            break
    return entry


def owner(lock, private):
    if lock == "rcu:read":
        return "rcu"
    path = lock.split(":", 1)[-1]
    cls = path.split(".", 1)[0]
    if cls in private:
        return "owner"
    if cls in {"file", "inode", "folio", "page", "task_struct",
               "address_space", "sock", "socket"}:
        return "core"
    return "unknown"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw_dir", type=pathlib.Path)
    parser.add_argument("scale_dir", type=pathlib.Path)
    parser.add_argument("output", type=pathlib.Path)
    args = parser.parse_args()
    sites, callers, functions = raw_records(args.raw_dir)
    entry = entry_summaries(callers, functions)
    rows = []
    for obj, (_, private, _) in OBJECTS.items():
        with (args.scale_dir / f"{obj}.tsv").open() as source:
            for crossing in csv.DictReader(source, delimiter="\t"):
                key = (crossing["module"], crossing["function"],
                       crossing["struct"], crossing["field"],
                       crossing["direction"], crossing["location"])
                local_contexts = sites.get(key, [])
                local = set.intersection(*local_contexts) if local_contexts else set()
                inherited = entry[(key[0], key[1])]
                held = local | inherited
                classes = {owner(lock, private) for lock in held}
                rows.append((obj, *key, crossing["transaction_family"],
                             show(local), show(inherited), show(held),
                             ",".join(sorted(classes)) or "none",
                             int(bool(local_contexts))))
    write_tsv(args.output,
              ("object", "module", "function", "struct", "field", "direction",
               "location", "transaction_family", "local_must", "callee_entry_must",
               "static_must", "lock_object_side", "ir_match"), rows)
    print(f"{len(rows)} crossing rows; {sum(int(r[-1]) for r in rows)} matched exact IR records")


if __name__ == "__main__":
    main()
