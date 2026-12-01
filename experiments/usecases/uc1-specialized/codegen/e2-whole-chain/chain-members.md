# The chain is seven functions, and the spills are 26, not 76

## An error this workstream introduced

Four reports said the read chain pays "76 extra stack stores, 45 of them in
`filemap_read`", and one note sized a cheaper package as "a shorter inlined
chain, since 45 of 76 are filemap_read". All four took `filemap_read` to be on
the chain because it is a read-path function and because an early script
grouped it with the others by name.

It is not on the chain. The compiled entry's own record says so:

```
package/entries.json -> scope_records["__x64_sys_pread64"]
  -> source_origins["__x64_sys_pread64"]["inlined"]  (198 names)
     new_sync_read           present
     shmem_file_read_iter    present
     copy_folio_to_iter      present
     filemap_read             absent
     generic_file_read_iter   absent
```

`vfs_read` reaches `new_sync_read`, which calls the file's `read_iter`; for
this tmpfs descriptor that is `shmem_file_read_iter`, which copies through
`copy_folio_to_iter`. `filemap_read` sits under `generic_file_read_iter`, a
different `read_iter` entirely, and is reached only by file systems that use
it.

## The measurement, redone on the actual chain

| Function | Native stores | Compiled stores | Extra | Instructions |
|---|---:|---:|---:|---:|
| `vfs_read` | 7 | 21 | 14 | 116 to 181 |
| `shmem_file_read_iter` | 5 | 13 | 8 | 150 to 194 |
| `ksys_pread64` | 1 | 5 | 4 | 42 to 46 |
| `rw_verify_area` | 0 | 0 | 0 | 28 to 62 |
| `__x64_sys_pread64` | 0 | 0 | 0 | 6 to 47 |
| **Total** | | | **26** | |

`new_sync_read` and `copy_folio_to_iter` have no separate symbol in either
image because they are inlined into their callers, which is consistent with
the source-origin record listing them.

So the read chain's spill cost is 26 stores over the five chain functions
that keep their own symbol. It is **101 over all thirty-eight** that do, once
the chain is derived from `entries.json` -- see
[chain-spills.md](chain-spills.md) -- and `filemap_read` contributes none of
it either way.

## What stands and what changes

Stands: the mechanism. The extra stores are still BPF register allocation,
not the frame pointer (`frames.md`) and not the optimization level
(`os-probe.md`); the fork chain's evidence for that is unaffected because
those fourteen functions were listed by reachability.

Changes:

- `bodygrowth.md` and `frames.md` quote 76 and 45; the chain's own figures
  are 26 and 14 (in `vfs_read`).
- `spills.md` used `filemap_read` from a unit that does contain it, to show
  the IR never gains a stack slot. That conclusion is about the pipeline and
  still holds, but the function is an example, not a chain member.
- `footprint.md`'s six-function page span included `filemap_read`; the real
  chain's span would be smaller still, so that conclusion is unaffected in
  direction.
- `headroom.md` offered "a shorter inlined chain" as a way to cross; with
  `filemap_read` gone the chain is already shorter than described, and the
  4.9 ns still has to come out of these five bodies.

## The lesson worth recording

Function lists in this workstream were written by hand and never checked against
the entry's own source-origin record. `entries.json` carries the reachable
set; anything measuring "the chain" should derive it from there. The commands
in this directory can be given any list, so the fix is which list is passed.

## Evidence

`TREE/inputs/usecases/specialization/specialized/package/entries.json` for
membership; `stackuse.py` run with the seven real functions for the table.
