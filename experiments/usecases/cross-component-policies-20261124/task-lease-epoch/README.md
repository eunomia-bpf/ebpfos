# Task-lease epoch adapter (W2)

Current status, 2026-11-26: the active request-deadline source directly reads
and writes task_lease_deadline_ns and task_lease_request_id in the two
recorded frozen-layout holes. It has no task-owned pointer/payload access
path. The current task_lease_epoch.c is only an optional stopped-value
snapshot of those inline fields, not an allocator or birth/free-hook layer.
No snapshot is installed, and population, ownership and lifetime remain
unproved. CONFIG_LINK_MIGRATION is absent; this does not make an epoch a
mandatory storage choice for the current inline source.

The snapshot still referenced ____task_lease_offsets from a retired header
that it no longer included. Its active branch now uses standard offsetof
against the actual proposed task_struct; the unused header with a stale
numeric deadline offset is removed. This is a compile-time source repair,
not new runtime validation or an image/configuration change. Existing-script syntax jobs1858 (frozen stub) and1859 (active snapshot with
-D and the existing1826 source overlay) both returned0. They retained101
and99 warnings respectively. Full logs are in ../source-results/W2-1858 and
W2-1859; w2-task-snapshot-source-plan.json records the commands. No BPF
object, normal/site admission, installed storage, image or guest was produced.

The records below describe earlier pointer/bio-table proposals and their
then-current syntax runs. They are historical, not a current installation or
compatibility verdict; raw results and earlier source revisions remain.

## Historical pointer and table adapter records


The layout verdict (`layout-classes-w2.json`) says `task_struct` needs the
epoch strategy: its added fields are not installable by CO-RE offsets or static
side storage, and the static `init_task` object is refused by `side-fields`.
This directory holds the one input that was missing — a per-task population and
ownership adapter — written against the existing snapshot API in
`runtime/link/epoch_snapshot.h`, not a new mechanism.

## What it is

`task_lease_epoch.c` (162 lines):

| Part | Contract it satisfies |
|---|---|
| `prepare()` | enumerates every live task with `for_each_process_thread` under `tasklist_lock` (read) into one stopped transaction and records each task's lease payload |
| `commit()` / `restore()` | writes the converted records and restores the saved payloads; both refuse a frame count that disagrees with the enumeration |
| `task_lease_allocate()` | creates the payload; `kzalloc(16, GFP_KERNEL)`, zero means "no lease". Called at first use and, in `prepare()`, for every live task that has none yet so the population is complete |
| `task_lease_release()` | frees it in the existing task-release path |
| three `__bpf_kfunc` wrappers | the entry points a component callback calls, registered through one `btf_kfunc_id_set` |

The payload is 16 bytes — exactly the two `u64` fields W2 reads — and it is
owned by the task, so it outlives any component version and both migration
directions write the same object.

## What it does not do

- It is not wired into `dup_task_struct`/`free_task` yet: the two hooks are
  written but nothing calls them, so no build in this tree allocates a payload
  outside the epoch transaction itself.
- It needs a `CONFIG_LINK_MIGRATION` build switch; the frozen configuration
  does not define it, so the file compiles to stubs there. Turning it on is an
  image change, which the freeze excludes.
- It carries no conversion IR of its own; the epoch build generates that from
  the old/new `task_struct` layouts.
- It does not prove the population complete for kernel threads and idle tasks;
  `for_each_process_thread` covers the task list under `tasklist_lock`
  (`for_each_thread` walks `thread_head`, which includes the leader, so each
  task is visited once), and the capacity bound (4096) fails the transaction
  rather than truncating it.
- A stop-the-world transaction is assumed, not enforced here: the adapter takes
  the task list's read lock, which prevents tasks from appearing or vanishing
  during the walk but does not stop a running task from changing its own lease.

## Verification done here

- `syntax-check.sh` runs the tree's own `build/init/.init_task.o.cmd` flag set
  (same compiler, target and defines). Four cases, error counts from the
  compiler:

  | Headers | `CONFIG_LINK_MIGRATION` | Result |
  |---|---|---|
  | pinned | off (stub path) | 0 errors |
  | pinned | on | 5 errors: `no member named 'task_lease'` — the field is not in the frozen header, as expected |
  | pinned + `task-lease-pointer.patch` | off (stub path) | 0 errors |
  | pinned + `task-lease-pointer.patch` | on (full adapter) | 0 errors |

  The last row is the one that matters: the adapter compiles against the real
  kernel headers when its field and its config are present.

  Queued repeat of that row as job 1630: its output is `0` (no `error:` line),
  and the command reports failure only because `grep -c` exits 1 when it finds
  no match — an exit-code artefact of the check, not a compiler error.
- No kernel, image, Native build; no guest; no publication. CC/LD/AR for the
  image are 0 in this step.

## What a run would still need

1. `CONFIG_LINK_MIGRATION=y` in a build of the pinned tree, with the file
   compiled into `init/` and the two hooks called from `dup_task_struct` and
   `free_task`.
2. The epoch build for `task_struct` (old/new layout pair, conversion IR) via
   `runtime/link/layout_update.py:prepare` with this adapter as the population.
3. A W2 component version published together with the epoch in one operation,
   and the key-request tail-latency measurement.

## The bio population adapter

`bio_lease_epoch.c` is the second adapter, for the other epoch class the
layout matrix names. A `bio` has no spare field and its slab object carries a
caller-owned `front_pad`, so its lease lives in a pointer-keyed xarray rather
than in the object: `bio_lease_get()` creates an entry at first use,
`bio_lease_put()` removes it, and `bio_lease_read()` returns the pair or
zeros. `prepare()` walks the xarray into one stopped transaction, and
`commit()`/`restore()` write and roll back the entries; three `__bpf_kfunc`
wrappers expose the same entry points as the task adapter.

Removal belongs at `bio_uninit()`, which every bio passes through before its
storage returns (`bio_free`, the percpu cache, and the explicit
`bio_init`/`bio_uninit` users). That is what stops a pointer key outliving its
bio and a reallocated bio inheriting a stale entry — a property of a
pointer-keyed table that object-embedded storage does not need.

Compile checks with the same `syntax-check.sh`: 0 errors with
`CONFIG_LINK_MIGRATION` and 0 on the stub path. Like the task adapter, nothing
calls its hooks yet, the config is not in the frozen image, and no epoch was
built or run.

## Hook call sites and headers

`lease-hooks.patch` is the wiring the adapters need, and it adds no new call
site to the frozen image: the task hooks ride the existing
`ebpfos_task_rule_fork`/`ebpfos_task_rule_free` pair in `kernel/fork.c`
(release before `bpf_task_storage_free`, allocate after the rule fork), and the
bio hook sits at `bio_uninit()` plus a clear in `bio_init()` so a
re-initialised bio cannot inherit the previous entry.

`task-lease.h` and `bio-lease.h` declare the hooks for the two call sites; the
declarations match the definitions (`task_lease_allocate` returns 0/-ENOMEM so
a failed birth fails the epoch transaction rather than hiding it).

Compile state of all four sources, via `syntax-check.sh`, with the field patch
and these headers in place: 0 errors for both adapters on the stub path and
with `CONFIG_LINK_MIGRATION`. The hook patch itself is not applied to the
kernel tree — it is a source deliverable, and applying it is part of the build
decision that `CONFIG_LINK_MIGRATION` already is.
