#!/usr/bin/env python3
"""Summarize exact in-Kbuild IR sites for a declared sample of kernel objects."""
import argparse
import collections
import csv
import pathlib

CORE = {"file", "inode", "folio", "page", "task_struct", "address_space",
        "sock", "socket"}

# An empty private set means the implementation stores state in shared VFS/MM
# structures. Module names refer to IR records, never to source-text matches.
OBJECTS = {
    "pipe": (("fs/pipe.c",), {"pipe_inode_info", "pipe_buffer"},
             ("pipefifo_fops", "pipeanon_fops")),
    "eventfd": (("fs/eventfd.c",), {"eventfd_ctx"}, ("eventfd_fops",)),
    "timerfd": (("fs/timerfd.c",), {"timerfd_ctx"}, ("timerfd_fops",)),
    "signalfd": (("fs/signalfd.c",), {"signalfd_ctx"}, ("signalfd_fops",)),
    "epoll": (("fs/eventpoll.c",), {"eventpoll", "epitem"}, ("eventpoll_fops",)),
    "anon_inode": (("fs/anon_inodes.c",), set(),
                   ("anon_inode_operations", "anon_inodefs_dentry_operations")),
    "ramfs_regular": (("fs/ramfs/inode.c", "fs/ramfs/file-mmu.c"), set(),
                      ("ramfs_file_operations", "ramfs_file_inode_operations")),
    "ramfs_dir": (("fs/ramfs/inode.c",), set(), ("ramfs_dir_inode_operations",)),
    "shmem_regular": (("mm/shmem.c",), {"shmem_inode_info"},
                      ("shmem_file_operations", "shmem_inode_operations", "shmem_aops")),
    "shmem_dir": (("mm/shmem.c",), {"shmem_inode_info"},
                  ("shmem_dir_inode_operations", "shmem_dir_operations")),
    "secretmem": (("mm/secretmem.c",), set(),
                  ("secretmem_fops", "secretmem_iops", "secretmem_aops", "secretmem_vm_ops")),
    "unix_socket": (("net/unix/af_unix.c",), {"unix_sock"},
                    ("unix_stream_ops", "unix_dgram_ops", "unix_seqpacket_ops")),
}


def family(cls, field):
    if cls in {"file", "inode", "address_space", "folio", "page", "task_struct"}:
        return {"file": "file_binding", "inode": "inode_mapping",
                "address_space": "folio_mapping", "folio": "folio_mapping",
                "page": "folio_mapping", "task_struct": "task_context"}[cls]
    if cls in {"sock", "socket"}:
        return "socket_binding"
    if cls == "pipe_buffer":
        return "pipe_buffer_transfer"
    if cls == "pipe_inode_info":
        return "pipe_ring" if field in {"head", "tail", "ring_size", "max_usage", "bufs"} else "pipe_liveness"
    if cls == "eventfd_ctx":
        return "eventfd_counter" if field in {"count", "flags"} else "eventfd_wait"
    if cls == "timerfd_ctx":
        return "timerfd_arm" if field in {"tintv", "ticks", "expired", "might_cancel"} else "timerfd_wait"
    if cls == "signalfd_ctx":
        return "signalfd_mask"
    if cls in {"eventpoll", "epitem"}:
        return "epoll_ready" if field in {"rdllist", "ovflist", "rdllink", "next"} else "epoll_interest"
    if cls == "shmem_inode_info":
        return "shmem_inode_state"
    if cls == "unix_sock":
        return "unix_peer" if field in {"peer", "listener", "vertex", "addr", "path"} else "unix_queue"
    raise ValueError(cls)


def read_raw(directory):
    accesses, tables, calls = [], [], collections.defaultdict(lambda: collections.defaultdict(set))
    for path in sorted(directory.glob("*.tsv")):
        for line in path.read_text().splitlines():
            p = line.split("\t")
            if len(p) < 3 or p[0] != "E2IR":
                continue
            pieces = pathlib.Path(p[2]).parts
            module = "/".join(pieces[pieces.index("source") + 1:])
            if p[1] == "access" and len(p) == 11:
                _, _, _, fn, cls, field, mode, confidence, loc, scope, mssa = p
                # A header-inlined access is not attributed to the C file alone.
                if not loc.split(":")[0].endswith(module):
                    continue
                accesses.append((module, fn, cls, field, mode, confidence, loc, scope, mssa))
            elif p[1] in {"table", "table_unresolved"} and len(p) == 6:
                tables.append((module, p[3], p[4], p[5], p[1]))
            elif p[1] == "call" and len(p) == 5:
                calls[module][p[3]].add(p[4])
    return accesses, tables, calls


def reachable(module, table_names, tables, calls):
    seeds = {fn for m, table, _, fn, kind in tables
             if m == module and table in table_names and kind == "table"}
    seen = set(seeds)
    queue = list(seeds)
    for fn in queue:
        for callee in calls[module].get(fn, ()):
            if callee not in seen:
                seen.add(callee)
                queue.append(callee)
    return seen


def write_tsv(path, header, rows):
    with path.open("w", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw_dir", type=pathlib.Path)
    parser.add_argument("out_dir", type=pathlib.Path)
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    accesses, tables, calls = read_raw(args.raw_dir)
    summary = []
    for obj, (modules, private, table_names) in OBJECTS.items():
        # File/dir variants share a translation unit. Table reachability is a
        # conservative slice; shared helpers may appear in both variants.
        slice_fns = reachable(modules[0], table_names, tables, calls) if obj in {
            "shmem_regular", "shmem_dir"} else None
        rows = []
        candidates = 0
        for module, fn, cls, field, mode, confidence, loc, scope, mssa in accesses:
            if cls in CORE and module in modules:
                if slice_fns is not None and fn not in slice_fns:
                    continue
                kind = "shared_core"
            elif cls in private and module not in modules:
                kind = "foreign_private"
            else:
                continue
            if confidence != "exact":
                candidates += 1
                continue
            rows.append((obj, kind, module, fn, cls, field, mode, confidence,
                         loc, scope, mssa, family(cls, field)))
        header = ("object", "crossing_kind", "module", "function", "struct", "field",
                  "direction", "confidence", "location", "scope_candidate", "memory_ssa",
                  "transaction_family")
        write_tsv(args.out_dir / f"{obj}.tsv", header, rows)
        selected = [t for t in tables if t[1] in table_names and t[0] in modules]
        write_tsv(args.out_dir / f"{obj}-tables.tsv",
                  ("module", "table", "slot", "target", "resolution"), selected)
        resolved = sum(t[4] == "table" for t in selected)
        unresolved = sum(t[4] == "table_unresolved" for t in selected)
        missing = len(set(table_names) - {t[1] for t in selected})
        indirect_functions = sum("<indirect>" in targets for module in modules
                                 for targets in calls[module].values())
        families = {r[-1] for r in rows}
        guarded = sum(r[9] != "-" for r in rows)
        scoped_share = f"{guarded / len(rows):.3f}" if rows else "0.000"
        summary.append((obj, ",".join(sorted(private)) or "shared-only", len(rows),
                        len(families), guarded, scoped_share, resolved, unresolved, missing,
                        indirect_functions, candidates))
    write_tsv(args.out_dir / "summary.tsv",
              ("object", "owned_structs", "exact_crossings", "transaction_families",
               "candidate_lock_rcu_scoped", "candidate_scope_share", "ops_slots_resolved", "ops_slots_unresolved",
               "ops_tables_missing", "functions_with_indirect_calls",
               "may_alias_candidates"), summary)
    print(f"{len(summary)} objects; {sum(r[2] for r in summary)} exact crossing rows")


if __name__ == "__main__":
    main()
