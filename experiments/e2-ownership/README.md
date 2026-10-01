# E2: field ownership in the pinned kernel

## Reproduce

Kernel commit `338c22f4f4729853a672f183980c351e097885bb`; Ubuntu Clang/libclang
18.1.3. The parser is libclang AST traversal, not a text search. It uses the
Kbuild commands in `.build/kernel-x86_64-selfhost-successor` and generated
headers/config in `.build/kunit-component-call-x86`. The latter has
`CONFIG_SHMEM=y` but not `CONFIG_TMPFS`, so `-DCONFIG_TMPFS=1` was supplied
to include tmpfs regular file operations. This is a reconstructed compile
configuration, not a tested kernel build. Seven C translation units parsed
without errors: `fs/{pipe,splice,open,file_table,read_write}.c`,
`mm/{shmem,filemap}.c`. Raw commands, diagnostics, calls and references are
under `results/e2-20261001/`.

```
python3 tools/ownership/run.py --build .build/kunit-component-call-x86 \
  --commands-from .build/kernel-x86_64-selfhost-successor \
  --clang-include results/e2-20261001/dev/usr/lib/llvm-18/include \
  --define CONFIG_TMPFS=1 --out results/e2-20261001 \
  --source fs/pipe.c --source fs/splice.c --source mm/shmem.c \
  --source mm/filemap.c --source fs/open.c --source fs/file_table.c \
  --source fs/read_write.c
python3 tools/ownership/test.py results/e2-20261001/scan
python3 tools/ownership/report.py results/e2-20261001 experiments/e2-ownership
```

The libclang header package was unpacked into the ignored result directory;
on a host with `libclang-18-dev` installed, use
`--clang-include /usr/lib/llvm-18/include`. The committed
[`access-graph.tsv`](access-graph.tsv) is the full field × function × source
directory × read/write × pointer path table for this slice (1,736 unique
references, including header inline functions). The
[`crossings.tsv`](crossings.tsv) table gives each proposed handle call site,
source line, direction and the syscall entry paths that statically reach it.
`R`, `W`, `RW` mean syntactic read, assignment and update; taking a field's
address is conservatively labeled `R` here, though the callee may mutate it.
Counts below exclude header inline definitions to avoid translation unit
duplication. A source site may execute zero, one or many times per syscall.

## Pipe boundary

Candidate owner: `fs/pipe.c` owns `pipe_inode_info` and `pipe_buffer` state.
The VFS `file` and `inode` and task identity stay with the core provider.
Direct foreign access totals **112 source sites**: 108 in `fs/splice.c`, two
in `mm/filemap.c`, two in `mm/shmem.c`. There are 48 additional core object
field uses within `fs/pipe.c`. One literal per-site lowering therefore has
160 candidate handle calls before alias analysis and call coalescing.

| Private field | Foreign read/write sites | Source files |
|---|---:|---|
| `pipe_inode_info.{head,tail,max_usage}` | 17, 15, 12 | `fs/splice.c`, `mm/filemap.c`, `mm/shmem.c` |
| `pipe_inode_info.{readers,writers,files}` | 7, 3, 2 | `fs/splice.c` |
| `pipe_inode_info.{rd_wait,wr_wait,bufs,ring_size,fasync_readers,fasync_writers}` | 2, 2, 1, 1, 1, 1 | `fs/splice.c` |
| `pipe_buffer.{len,flags,offset,page,ops,private}` | 21, 9, 7, 7, 3, 1 | `fs/splice.c` |

The exact function and pointer path for each row are in `crossings.tsv`;
examples include `splice_pipe_to_pipe: ibuf->len` (read and update),
`add_to_pipe: pipe->head` (read and write), and
`filemap_splice_read: pipe->max_usage` (read). `fs/splice.c` is a shared
implementation with file, page and iterator dependencies, so moving the
entire file into the pipe owner would reduce the counted direct crossings to
four while importing unrelated state and operations. The smaller boundary
keeps splice outside and requires typed pipe buffer/ring operations, not
independent scalar getters for each field.

## Tmpfs regular file boundary

Candidate owner: the regular file handlers and private `shmem_inode_info`
state in `mm/shmem.c`. The scanner found 92 private field sites in its owner
and **zero** direct foreign `shmem_inode_info` sites in these seven units.
It also found **169** accesses from `mm/shmem.c` to shared core objects and
two accesses to the pipe provider in its splice read path. A literal lowering
thus has 171 candidate handle calls. A practical contract would batch inode
size/mapping transactions and folio operations instead of issuing a handle
call for every scalar field access.

| Core object touched by `mm/shmem.c` | Field sites | Frequent fields |
|---|---:|---|
| `inode` | 115 | `i_mapping` 29, `i_size` 21, `i_sb` 15 |
| `address_space` | 29 | `i_pages` 14, `nrpages` 6 |
| `task_struct` | 11 | `cred` 4, `personality` 4 |
| `file` | 7 | `f_mapping` 5 |
| `folio` | 7 | nested folio union fields |
| pipe provider | 2 | `pipe_inode_info.{head,max_usage}` |

For comparison, `fs/pipe.c` touches `file` 28 times, `inode` 15 times and
`task_struct` five times. Neither owner directly touches a `page` field in
this slice, although both use page/folio APIs and pointers extensively.

## Static syscall path frequency

This is a direct call graph rooted at file operation or syscall handlers.
The entry dispatch itself is selected manually from the kernel's operation
tables. Numbers are distinct crossing **source sites reachable** from each
entry, not measured dynamic calls. The graph ignores indirect calls and may
include infeasible branches or same-named functions in different files.

| Entry | Pipe foreign sites | Pipe core sites | Shmem core sites | Shmem→pipe sites |
|---|---:|---:|---:|---:|
| `anon_pipe_read` | 0 | 2 | 0 | 0 |
| `anon_pipe_write` | 0 | 3 | 0 | 0 |
| `do_splice` | 30 | 2 | 0 | 0 |
| `shmem_file_read_iter` | 0 | 0 | 28 | 0 |
| `shmem_file_write_iter` | 0 | 0 | 2 | 0 |
| `shmem_file_splice_read` | 3 | 0 | 28 | 2 |
| `shmem_file_splice_write` | 23 | 0 | 0 | 0 |

## Verdict and limits

This slice supports **automatic inventory and candidate boundary selection**:
Clang recovers field identity, access mode, source subsystem and pointer
expression, and the graph exposes splice as the expensive pipe neighbor.
It does **not** establish that automatic boundary cutting is ready. A naive
field rewrite creates hundreds of sites and breaks atomic ring/folio
transactions. A useful componentizer needs interprocedural alias and escape
analysis, function pointer and operation table resolution, lock scope and
wait queue mapping, RCU lifetime analysis, and a way to preserve mutation
through addresses and helper calls. In particular, direct field counts miss
pointer escape and semantic dependencies. The seven unit slice is not a
whole-kernel graph; additional users in `io_uring`, drivers, modules or
other configurations may increase the crossing count. These are lower bounds
for this configuration and source set, not a proof of ownership isolation.

Phase 1 claims no guest execution. This is a host Clang analysis; no verifier or
arena safety claim follows from it. Arena compat components provide
isolation, not verification.

## Phase 2: LLVM IR inside Kbuild

The normal Kbuild compiled seven objects from an **archive of the parent
repository's pinned kernel gitlink** `8c22fefe7184f8e855bb08bc61dcd30fae043f5f`.
The archive and its build are under `results/e2-ir-20261001/`. Its real
`.config` has `CONFIG_TMPFS=y`, `CONFIG_SHMEM=y`, `CONFIG_DEBUG_INFO=y`,
`CONFIG_KPROBES=y`, and `CONFIG_KPROBE_EVENTS=y`. The build used `LLVM=1`,
`-j6`, `nice -n 10`, and
`KCFLAGS=-fpass-plugin=/workspaces/repository/results/e2-ir-20261001/ownership.so`.
The plugin is [`ir_pass.cpp`](../../tools/ownership/ir_pass.cpp), registered at
the LLVM new pass manager pipeline start. It reads typed GEPs and Clang TBAA
offsets, AA alias results, MemorySSA memory-use/def classes, DWARF field
names, `file_operations`/`pipe_buf_operations` initializers, explicit field
address escapes, and lock/wait/RCU call sites. The operation table resolution
is in [`ir-tables.tsv`](ir-tables.tsv). Lock scopes are *candidates* based on
dominance and postdominance of acquire/release calls; they do not yet verify
lock object identity or all control-flow paths.

[`ir-crossings.tsv`](ir-crossings.tsv) records all classified IR memory
operations in the owner source files; [`ir-counts.tsv`](ir-counts.tsv) separates
TBAA/direct-pointer `exact` records from AA `may-alias` candidates. The exact
counts are **IR memory operations**, not unique C sites or runtime calls.
Header inline operations are excluded from these boundary counts because
their ownership and source provenance need separate treatment.

| Boundary crossing kind | Exact IR operations | May-alias candidates |
|---|---:|---:|
| Pipe private state used outside `fs/pipe.c` | 133 | 1,089 |
| Pipe owner importing core objects | 59 | 563 |
| Shmem owner importing core objects | 130 | 990 |
| Shmem owner importing pipe state | 8 | 13 |

The shmem-to-pipe eight are also included in pipe's 133 foreign operations;
there are **322 distinct exact IR operations** across the two proposed
boundaries. [`contract.yaml`](contract.yaml) groups them into seven typed
transaction families: pipe ring, pipe liveness, pipe buffer transfer, file
binding, inode mapping, folio mapping, and task context. This is a proposal,
not a generated implementation or a proof that the operations can be made
atomic. The AA candidates are deliberately excluded from the 322 because
they can include false matches. Conversely, pointer flows through memory and
indirect helpers are not completely resolved, so 322 is not a complete
crossing count.

The IR fixture test checks field zero, an address passed to a helper, an
operation-table initializer, and a mutex scope candidate. Raw compiler
outputs are in `results/e2-ir-20261001/pinned-ir/` and
`pinned-kbuild.log`. Guest execution and dynamic frequency are pending.
