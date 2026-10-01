#!/usr/bin/env python3
"""Classify ownership-pass records without promoting AA candidates to facts."""
import argparse
import collections
import csv
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
KERNEL = str(ROOT / "kernel") + "/"
CORE = {"file", "inode", "page", "folio", "task_struct", "address_space"}
PIPE = {"pipe_inode_info", "pipe_buffer"}


def transaction(cls, field):
    if cls == "pipe_buffer":
        return "pipe_buffer_transfer"
    if cls == "pipe_inode_info":
        return ("pipe_ring" if field in {"head", "tail", "ring_size", "max_usage", "bufs"}
                else "pipe_liveness")
    if cls == "file":
        return "file_binding"
    if cls == "inode":
        return "inode_mapping"
    if cls in {"address_space", "folio", "page"}:
        return "folio_mapping"
    return "task_context"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw_dir", type=pathlib.Path)
    p.add_argument("out_dir", type=pathlib.Path)
    a = p.parse_args()
    a.out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    tables = []
    for path in sorted(a.raw_dir.glob("*.c.tsv")):
        source = path.name.removesuffix(".tsv")
        for line in path.read_text().splitlines():
            parts = line.split("\t")
            if len(parts) < 3 or parts[0] != "E2IR":
                continue
            if parts[1] == "table" and len(parts) == 6:
                tables.append((source, parts[3], parts[4], parts[5]))
            if parts[1] != "access" or len(parts) != 11:
                continue
            _, _, module, func, cls, field, mode, confidence, loc, scope, mssa = parts
            origin = loc.split(":")[0]
            source_suffix = "/" + pathlib.Path(module).parent.name + "/" + source
            if not origin.endswith(source_suffix):
                continue  # header inline uses have separate ownership/provenance
            memberships = []
            if cls in PIPE and source != "pipe.c":
                memberships.append(("pipe", "foreign_private"))
                if source == "shmem.c":
                    memberships.append(("shmem", "pipe_import"))
            elif source == "pipe.c" and cls in CORE:
                memberships.append(("pipe", "core_import"))
            elif source == "shmem.c" and cls in CORE:
                memberships.append(("shmem", "core_import"))
            for boundary, kind in memberships:
                rows.append((boundary, kind, source, func, cls, field, mode,
                             confidence, loc, scope, mssa, transaction(cls, field)))
    columns = ("boundary", "kind", "module", "function", "struct", "field", "mode",
               "confidence", "location", "scope_candidate", "memory_ssa", "transaction")
    with (a.out_dir / "ir-crossings.tsv").open("w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(columns)
        w.writerows(rows)
    with (a.out_dir / "ir-tables.tsv").open("w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(("module", "table", "slot", "function"))
        w.writerows(tables)
    counts = collections.Counter((r[0], r[1], r[7], r[11]) for r in rows)
    with (a.out_dir / "ir-counts.tsv").open("w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(("boundary", "kind", "confidence", "transaction", "ir_operations"))
        w.writerows((*key, count) for key, count in sorted(counts.items()))
    print(f"{len(rows)} classified IR memory operations; {len(tables)} operation-table entries")


if __name__ == "__main__":
    main()
