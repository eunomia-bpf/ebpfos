# Exact field crossing lock-path candidates (2026-10-02)

E2's in-Kbuild `mustlock` record uses forward must analysis: each basic-block
merge intersects held lock keys. The planner now joins that record to each
exact field `handle_call` crossing in local and combined cuts. Repeated IR
accesses at one source location are intersected again, so a key present in
only some records is omitted. Every selected field crossing had a matching
record in this build.

| Cut | Field sites | Named path candidates | Unknown operand kinds | Repeated-location sites |
| --- | ---: | ---: | ---: | ---: |
| eventfd local | 17 | 2 | 0 | 0 |
| eventfd combined | 26 | 2 | 3 | 0 |
| pipe local | 183 | 6 | 17 | 3 |
| pipe combined | 194 | 20 | 18 | 3 |
| brd and dummy | 0 | 0 | 0 | 0 |

The named combined paths are `spin:eventfd_ctx.wqh` (2),
`spin:inode.i_lock` (6), and `spin:pipe_inode_info.rd_wait` (14). The
`mutex:unknown` records remain in `must_lock_unknown_kinds` and are never
promoted to a path. These names describe field paths, not runtime lock object
identities. E2's intra-function analysis does not establish cross-function
handoff, pointer lifetime, or that a handle transaction preserves the lock.

The contract adds these labels only; its cut, crossings, BTF checks, import
type evidence and 337-candidate coverage are unchanged. Raw rerun:
`results/p-must-lock-20261002/`. This static audit did not execute a guest.
