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
their ownership and source provenance need separate treatment. Anonymous or
nested DWARF fields that cannot be named retain an `@bit` offset; the owning
struct and byte offset remain known, but the contract field name needs review.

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
operation-table initializer, a mutex scope candidate, and the optional trace
instrumentation section. Raw final compiler outputs are in
`results/e2-ir-20261001/final-ir/` and `final-kbuild.log`. The pass also emits
260 explicit pointer escape records, 520 synchronization call records, and
16,764 **may-modref helper candidates** in this slice; the last count is
deliberately conservative and includes false positives. These counts are in
[`ir-effects-counts.tsv`](ir-effects-counts.tsv). Only 33 of 330 boundary-view
exact records have a lock scope candidate; 297 have unknown scope. RCU calls
are recorded, but no RCU crossing scope is established by this pass. The
MemorySSA check identifies memory uses and defs and traces a pointer load
when its clobber is an explicit store of a known field address; general
interprocedural pointer flow remains unresolved.

## Measured crossing executions in KVM

The optional `E2_INSTRUMENT=1` mode inserts `__trace_bputs` at **exact IR
crossing operations only**, with format pointers in the kernel's
`__trace_printk_fmt` section. The guest image was built from the pinned source
archive with `CONFIG_TMPFS=y`, `CONFIG_DEBUG_INFO=y`, tracing and serial
console enabled. `CONFIG_EBPFOS` was disabled in this **guest build only**:
the pinned commit's substrate otherwise fails vmlinux link on undefined
`asm_ebpfos_runtime_irq_vector`. The instrumented image SHA-256 is
`c05039a656b6c441f91f75d103db8be556ac215d4a7ab493d9460e8b2d0e5743`.

The real KVM run used four vCPUs and 2 GiB RAM. Raw console and provenance:
`results/e2-kvm-20261001T081017Z/`. Every six single-syscall workload
operation returned 4096 bytes as expected; the BusyBox `dd | cat` pipeline
also completed. The trace held 300/300 entries, including 14 operation
markers, with no reported ring-buffer loss. Of 286 `E2SITE` events, 173 fell
between workload markers; 113 occurred during setup or teardown.
[`dynamic-counts.tsv`](dynamic-counts.tsv) has the transaction breakdown and
[`dynamic-sites.tsv`](dynamic-sites.tsv) has function/field/site counts.
Every one of the 98 unique dynamic site IDs matches an exact static IR record.

| Operation | Measured crossing executions |
|---|---:|
| `write(pipe, 4096)` | 2 |
| `read(pipe, 4096)` | 1 |
| `write(tmpfs, 4096)` | 11 |
| `read(tmpfs, 4096)` | 6 |
| `splice(tmpfs → pipe, 4096)` | 24 |
| `splice(pipe → tmpfs, 4096)` | 33 |
| BusyBox `dd | cat`, one 4096 byte block | 96 across the full pipeline |

These are observed execution counts for the selected exact crossing
instructions in one guest run. They are a measured precursor to `D_L`, **not
`D_L` itself**: no Linux provider was retired and no handle calls were
installed. The instrumentation observes memory operations, including repeated
loop iterations and setup paths; it does not prove that one operation maps to
one future handle call. The guest is otherwise idle, but trace markers do not
exclude unrelated guest work if the experiment is repeated with more activity.

The raw blocker sequence was: (1) initial full image link failed on the
unrelated eBPFOS IRQ symbol; (2) the first KVM run had no serial console;
(3) the second KVM run had markers but no site records because the format
section was missing. The third KVM run produced the counts above. This
sequence is recorded for coordinator review; no further guest workaround is
being pursued in this lane.

## Phase 3: wider object sample

The plugin was run inside ordinary Kbuild on 13 selected objects from an
archive of parent gitlink `b19450ad770d57c7da489c62ff2adb014d4801b2`.
The real config has `CONFIG_TMPFS=y`, `CONFIG_UNIX=y`, and debug info. Build
used Clang/LLVM 18.1.3, `nice -n 10`, and `-j6`. Raw IR, config, and logs are
in `results/e2-scale-20261001/`. Each object has a crossing TSV and an ops
table TSV in [`scale/`](scale/); [`summary.tsv`](scale/summary.tsv) is the
machine-readable summary. The original [`contract.yaml`](contract.yaml)
retains its `e2-draft-1` format for lane Z, documented in
[`tools/ownership/README.md`](../../tools/ownership/README.md).

| Object | Owned private struct(s) | Exact crossings | Families | Candidate scoped share | Ops slots resolved / unresolved / table missing |
|---|---|---:|---:|---:|---:|
| Pipe | `pipe_inode_info`, `pipe_buffer` | 192 | 6 | 15/192 (7.8%) | 16 / 0 / 0 |
| Eventfd | `eventfd_ctx` | 25 | 2 | 10/25 (40.0%) | 6 / 0 / 0 |
| Timerfd | `timerfd_ctx` | 10 | 2 | 2/10 (20.0%) | 5 / 0 / 0 |
| Signalfd | `signalfd_ctx` | 23 | 2 | 9/23 (39.1%) | 5 / 0 / 0 |
| Epoll | `eventpoll`, `epitem` | 31 | 4 | 9/31 (29.0%) | 5 / 0 / 0 |
| Anonymous inode | shared VFS state | 9 | 2 | 0/9 (0%) | 3 / 0 / 0 |
| Ramfs regular | shared VFS state | 13 | 2 | 0/13 (0%) | 10 / 0 / 0 |
| Ramfs directory | shared VFS state | 13 | 2 | 0/13 (0%) | 10 / 0 / 0 |
| Shmem regular | `shmem_inode_info` | 48 | 4 | 10/48 (20.8%) | 18 / 0 / 0 |
| Shmem directory | `shmem_inode_info` | 60 | 3 | 5/60 (8.3%) | 12 / 0 / 1 |
| Secretmem | shared VFS/MM state | 9 | 3 | 0/9 (0%) | 7 / 0 / 0 |
| Unix socket | `unix_sock` | 138 | 4 | 29/138 (21.0%) | 49 / 0 / 0 |

These 12 slices contain 571 exact crossing rows grouped into 36 per-object
transaction-family instances (526 unique IR sites after removing overlap).
Only 89/571 rows (15.6%) have a candidate lock/RCU scope. The pass also
emits 4,709 AA may-alias candidates, which are excluded from exact counts.
The sampled owner modules also contain 288 per-object function instances with
an indirect call; resolving a table initializer does not resolve the runtime
target of those calls.
The missing shmem-directory table is `shmem_dir_operations`, supplied by
shared VFS code rather than defined in `mm/shmem.c`; anonymous inode file
operations are passed to its factory at runtime. Ramfs has no private inode
state; its regular and directory rows share setup helpers and are intentionally
overlapping. Shmem regular/directory rows use reachability from their ops
table entries; shared helpers appear in both.

The sample supports automating *discovery* and a first grouping for many
objects, especially self-contained fd types. It does not establish automatic
componentization at scale: shared VFS/MM structures, indirect operation
tables, pointer escape, and mostly unknown synchronization still require
semantic ownership decisions. The family collapse is a proposed API surface,
not a proof that each family can be atomic or lifetime-safe.

### Measured subset

An instrumented image from the same pinned source ran in a real KVM guest
with four vCPUs and 2 GiB RAM. Its SHA-256 is
`aa31349f470a75abf99c150556dfa00f6ec26973ef0c2b11e942b71f2ff76f37`.
The guest completed all 14 individual syscall checks and the BusyBox
`dd | cat` pipeline. The ftrace ring contained 419/419 entries. Raw console,
image build log, and parsed counts are under
`results/e2-kvm-20261001T083144Z/` and `results/e2-scale-20261001/`.
All 137 measured operation/site pairs matched an exact IR record from the
counting build; 221 crossing executions occurred inside the markers.

| Single syscall or operation | Exact crossing executions |
|---|---:|
| `write(pipe, 4096)` / `read(pipe, 4096)` | 2 / 1 |
| `write(tmpfs, 4096)` / `read(tmpfs, 4096)` | 12 / 6 |
| `splice(tmpfs → pipe, 4096)` / `splice(pipe → tmpfs, 4096)` | 24 / 33 |
| `write(eventfd, 8)` / `read(eventfd, 8)` | 5 / 5 |
| `timerfd_settime` / `read(timerfd, 8)` | 2 / 2 |
| `epoll_ctl(ADD)` / `epoll_wait(1)` | 13 / 4 |
| `write(unix stream, 8)` / `read(unix stream, 8)` | 9 / 6 |

[`scale-dynamic-counts.tsv`](scale-dynamic-counts.tsv) has the transaction
breakdown; [`scale-dynamic-sites.tsv`](scale-dynamic-sites.tsv) has site-level
counts. The BusyBox pipeline contributed 97 events across multiple syscalls.
These are per-operation executions of selected exact IR sites, a measured
precursor to `D_L`. No provider was retired and no handle call executed;
therefore the numbers are not actual `D_L` values. The eventfd, timerfd,
epoll, and Unix measurements cover shared core fields in their owner modules;
private fields local to the owner are not counted as boundary crossings.

## Phase 4: synchronization and lifetime evidence

The pass now emits a forward, CFG-intersection **must-held** lockset for each
exact IR access. Direct-only local callees inherit the intersection of their
known in-module callers' locksets; exported and address-taken functions start
with an empty entry set. Lock keys include the lock kind and a typed IR field
path when one survives lowering. `unknown` paths are retained rather than
assigned to an object. [`sync-static.tsv`](sync-static.tsv) contains all 571
crossing rows: every row matches an exact IR access, 92 have a nonempty
must-held set, and only 48 identify an owner/core/RCU side.

The same pinned kernel archive was rebuilt with `CONFIG_LOCKDEP=y`,
`CONFIG_PROVE_LOCKING=y`, `CONFIG_LOCK_STAT=y`, `CONFIG_TMPFS=y`, and
`CONFIG_UNIX=y`. A real four-vCPU, 2 GiB KVM guest ran the phase 3 workloads
plus concurrent pipe readers/writers, splice producer/consumer, epoll
waiter/signaler, and Unix socket senders/receivers. All four stress groups
completed 96 operations each. Lockdep's acquire/acquired/release tracepoints
and the exact IR-site trace share a global trace clock. The trace retained
42,241/42,241 entries; raw console, per-execution locksets, config, and build
log are under `results/e2-sync-kvm-20261001T084427Z/` and
`results/e2-sync-20261001/`. It recorded 4,568 crossing executions at 145
site IDs. [`sync-dynamic-sites.tsv`](sync-dynamic-sites.tsv) summarizes each
observed site's lock classes, unique lock instances, RCU read count, and
IRQ/preemption state; the raw per-execution addresses remain in `results/`.

[`sync/crossings.tsv`](sync/crossings.tsv) compares static and dynamic lock
*sides* per crossing row: 2 agree, 2 have both agreement and a dynamic-only
side, 70 are dynamic-only, 72 have no classifiable lock evidence, and 425
were not executed. This is a side-level comparison; matching lock class or
side does not show that the held instance protects the accessed instance.
The static analysis omits indirect callers and many outer VFS lock scopes.
The ftrace lock acquire event precedes physical acquisition; site events
cannot run while their task blocks on that lock, but unusual nested callbacks
remain a limit of this reconstruction. RCU read sections are represented by
lockdep's `rcu_read_lock` class, and ftrace flags give IRQ/preemption state.
