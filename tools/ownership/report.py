#!/usr/bin/env python3
"""Turn raw Clang references into the two proposed component boundaries."""
import collections
import csv
import pathlib
import sys

raw = pathlib.Path(sys.argv[1])
out = pathlib.Path(sys.argv[2])
kernel = str(pathlib.Path(__file__).resolve().parents[2] / "kernel") + "/"
with (raw / "accesses.tsv").open() as f:
    accesses = list(csv.DictReader(f, delimiter="\t"))
with (raw / "calls.tsv").open() as f:
    calls = list(csv.DictReader(f, delimiter="\t"))
graph = collections.defaultdict(set)
for c in calls:
    graph[c["caller"]].add(c["callee"])
entries = ("anon_pipe_read", "anon_pipe_write", "do_splice",
           "shmem_file_read_iter", "shmem_file_write_iter",
           "shmem_file_splice_read", "shmem_file_splice_write")
reachable = {}
for entry in entries:
    seen, queue = {entry}, [entry]
    while queue:
        for callee in graph[queue.pop()]:
            if callee not in seen:
                seen.add(callee)
                queue.append(callee)
    reachable[entry] = seen

out.mkdir(parents=True, exist_ok=True)
with (out / "access-graph.tsv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=accesses[0], delimiter="\t", lineterminator="\n")
    w.writeheader()
    w.writerows({key: (value if value else "<unknown>") for key, value in a.items()}
                for a in accesses)

core = {"file", "inode", "page", "folio", "task_struct", "address_space"}
rows = []
for a in accesses:
    file = a["function_file"].removeprefix(kernel)
    if not a["function_file"].startswith(kernel) or not file.endswith(".c"):
        continue
    for boundary, owner, private in (
            ("pipe", "fs/pipe.c", {"pipe_inode_info", "pipe_buffer"}),
            ("shmem", "mm/shmem.c", {"shmem_inode_info"})):
        kind = None
        if a["struct"] in private and file != owner:
            kind = "foreign_private_access"
        elif a["struct"] in core and file == owner:
            kind = "core_object_access"
        elif boundary == "shmem" and file == owner and a["struct"] in {"pipe_inode_info", "pipe_buffer"}:
            kind = "pipe_provider_access"
        if kind:
            rows.append({"boundary": boundary, "kind": kind, "struct": a["struct"],
                         "field": a["field"], "mode": a["mode"],
                         "function": a["function"], "source": file,
                         "line": a["line"], "pointer_path": a["pointer_path"] or "<unknown>",
                         "reachable_from": ",".join(e for e in entries if a["function"] in reachable[e]) or "<not-reached>"})
fields = ("boundary", "kind", "struct", "field", "mode", "function", "source",
          "line", "pointer_path", "reachable_from")
with (out / "crossings.tsv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields, delimiter="\t", lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
print("crossing source sites:", dict(collections.Counter((r["boundary"], r["kind"]) for r in rows)))
