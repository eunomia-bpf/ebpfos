#!/usr/bin/env python3
"""Summarize private pipe/eventfd state relevant to cutover quiescence."""
import argparse
import collections
import csv
import pathlib

from scale_report import write_tsv
from sync_static import raw_records, show

OWNED = {"pipe_inode_info": "pipe", "pipe_buffer": "pipe",
         "eventfd_ctx": "eventfd"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw_dir", type=pathlib.Path)
    parser.add_argument("output", type=pathlib.Path)
    parser.add_argument("--dynamic-sites", type=pathlib.Path)
    parser.add_argument("--site-output", type=pathlib.Path)
    args = parser.parse_args()
    locksets, _, _ = raw_records(args.raw_dir)
    observed = {}
    if args.dynamic_sites:
        with args.dynamic_sites.open() as source:
            for row in csv.DictReader(source, delimiter="\t"):
                observed[(row["module"], row["function"], row["struct"],
                          row["field"], row["direction"], row["source_line"])] = row
    groups = collections.defaultdict(list)
    sites = collections.Counter()
    for path in sorted(args.raw_dir.glob("*.tsv")):
        for line in path.read_text().splitlines():
            p = line.split("\t")
            if len(p) != 11 or p[:2] != ["E2IR", "access"] or p[7] != "exact":
                continue
            pieces = pathlib.Path(p[2]).parts
            if "source" not in pieces or p[4] not in OWNED:
                continue
            module = "/".join(pieces[pieces.index("source") + 1:])
            function, cls, field, direction, loc = p[3], p[4], p[5], p[6], p[8]
            key = (module, function, cls, field, direction, loc)
            sites[key] += 1
            if not loc.split(":")[0].endswith(module):
                continue
            contexts = locksets.get(key, [])
            must = set.intersection(*contexts) if contexts else set()
            groups[(OWNED[cls], cls, field, direction)].append((module, function, must))
    rows = []
    for (obj, cls, field, direction), uses in sorted(groups.items()):
        locks = set.intersection(*(u[2] for u in uses))
        rows.append((obj, cls, field, direction, len(uses),
                     ",".join(sorted({u[0] for u in uses})),
                     ",".join(sorted({u[1] for u in uses})), show(locks)))
    write_tsv(args.output,
              ("object", "struct", "field", "direction", "exact_ir_accesses",
               "modules", "functions", "must_lock_at_every_access"), rows)
    if args.site_output:
        site_rows = []
        for (module, function, cls, field, direction, loc), ir_count in sorted(sites.items()):
            key = (module, function, cls, field, direction, loc)
            contexts = locksets.get(key, [])
            must = set.intersection(*contexts) if contexts else set()
            dynamic = observed.get((pathlib.Path(module).name, function, cls, field,
                                    direction, loc.split(":")[-1]), {})
            site_rows.append((OWNED[cls], module, function, cls, field, direction,
                              loc, ir_count, show(must), dynamic.get("executions", 0),
                              dynamic.get("must_lock_classes", "-"),
                              dynamic.get("observed_lock_classes", "-"),
                              dynamic.get("same_object_lock_executions", 0),
                              dynamic.get("must_same_object_lock_classes", "-"),
                              dynamic.get("rcu_read_executions", 0),
                              dynamic.get("irq_disabled_executions", 0),
                              dynamic.get("preempt_disabled_executions", 0)))
        write_tsv(args.site_output,
                  ("object", "module", "function", "struct", "field", "direction",
                   "location", "ir_operations", "static_must", "dynamic_executions",
                   "dynamic_must_classes", "dynamic_observed_classes",
                   "same_object_lock_executions", "must_same_object_lock_classes",
                   "rcu_read_executions", "irq_disabled_executions",
                   "preempt_disabled_executions"), site_rows)
    print(f"{len(rows)} owned field/direction groups")


if __name__ == "__main__":
    main()
