# Recover cooperative selection with an unusable manager

The shared cooperative client can now recover a pending trial using a fresh
ordinary manager. Two KVM boots pass **1,080 SQLite requests, four exact
native/compiled stdout/hash comparisons and ten overlapping workload pairs**.
Two workers incur four real frozen-map failures, perform four acknowledged
recoveries and retain their live mappings and SQLite connections. Observers
count **462 worker compiled calls plus 18 setup calls**. Native sibling leaders
have zero compiled hits. **New linked names 0; per-call cost unmeasured; full
stateful PoCs 5/6 remain unaccepted.**

Raw: `results/rt-cooperative-recovery-20261019-01/`. The constructor source
probe's raw output is `results/rt-groups-writers-20261019-01/`; its limitations
are recorded below. Both are scoped steps through `tools/rt.py`, not image
batches or private runners.

## Why the public recovery operation was missing

The low-level owner already retains both code leases when selection restoration
fails, and accepts another manager as an argument. The public cooperative API
stores one manager internally. Reopening that initialized owner returns EBUSY;
retrying finish/close against its frozen map cannot restore it. Previously an
application had to manipulate the internal manager pointer or abandon the owner.

`rt_cooperative_recover(state, manager_path)` checks the calling-task owner and
requires an unacknowledged pending operation. The existing manager loader checks
the request layout and performs an ordinary sleepable BPF load. Recovery uses
the existing rollback operation with that fresh manager. A preparation or
restoration error retains the original manager, pending journal and both leases.
Success discards the incoming trial lease, restores the previous selection and
replaces the unusable manager. This is cold work: no instruction, lookup, lock,
atomic or counter is added to component calls. Existing task routing overhead
is not measured or claimed zero. No kernel, verifier, budget or KOperation
change is made.

## Actual failures, recoveries and shared state

The optional `--recover-views` workload uses one fresh owner on a pthread in
each of two process groups. Each first selects unchanged mmap, opens a mapping
and SQLite connection, then starts the eager trial. Freezing the actual loaded
manager request map makes rollback fail with EPERM before dispatch. The owner
conservatively keeps selection pending and both graph descriptors. Commit
returns EOWNERDEAD; begin and close return EBUSY. Missing and wrong-layout
manager paths return ENOENT and EPROTOTYPE while descriptor liveness and the
pending state remain unchanged. Fresh-manager recovery acknowledges restoration
of the pre-trial view and releases the incoming trial descriptor.

Each worker then freezes its new manager and attempts normal close. That
native-selection attempt fails with EPERM, retains the previous graph and is
recovered by another fresh manager. Both workers subsequently validate the
original alias bytes and reuse/close the original SQLite connection. All later
native/unchanged/eager/mixed/reverse batches run; worker close and both producer
journal rollbacks finish native. The common exec receipt confirms descendant
drain. These four frozen failures are pre-dispatch failures; this run does not
inject loss of a reply after a successful selection.
[All 48 recovery rows](../../archive/experiments/rt-live/cooperative-recovery-20261019-01-data/recovery.csv),
[named receipts](../../archive/experiments/rt-live/cooperative-recovery-20261019-01-data/live/named-commands.csv).

There are 24 actual compiled recovery/control observations and 24 native-arm
rows; native rows skip the transport fault injection and retain the same real
mapping/connection checks. The ordinary 64 compatibility observations also pass.
Both process groups share one read-only immutable database inode. Within each
group, the selected worker and its native leader share the address space and
descriptor table; the two leaders’ 80 combined mmap calls per boot have zero compiled
hits. Both versions retain native Linux mapping synchronization, lifetimes,
reference handling and state transitions. Application queries pause during
pending recovery; cold manager loading itself may issue ordinary syscalls and
both compatible pinned versions remain available for them.
[Objects](../../archive/experiments/rt-live/cooperative-recovery-20261019-01-data/objects.csv),
[checks](../../archive/experiments/rt-live/cooperative-recovery-20261019-01-data/checks.csv),
[native leaders](../../archive/experiments/rt-live/cooperative-recovery-20261019-01-data/leaders.csv).

The 462 worker counts include diagnostics and transport-related calls; they
are aggregate per thread/version, not per-cell or post-recovery call attribution.
Recovery success is the actual kernel service acknowledgement plus owner/lease
and subsequent object checks. No exact physical program-reclamation observation,
arbitrary suspended-stack quiescence, asynchronous routing, layout migration,
joint effect undo or atomic process-wide sibling switch is inferred. Completed
mapping effects survive code restoration. Native allocation algorithms still
own the mutable state; these are not two independent compiled allocators.
[Counts](../../archive/experiments/rt-live/cooperative-recovery-20261019-01-data/worker-counts.csv),
[shared readback](../../archive/experiments/rt-live/cooperative-recovery-20261019-01-data/live/readback.csv).

All workload intervals are observer-attached diagnostics with no price credit.
The previous probe-free policy-catalogue benefit is a separate result; no new
speedup or per-call distribution is claimed here.

## Credential-constructor barrier and bounded source work

To move beyond read-only group-list implementations, the common named source
pipeline selects original setgroups, set_current_groups, set_groups and
groups_sort. A second cut adds the real gid_cmp callback and uses the larger
already-built checked native catalogue/image. This is not a causal one-rule
comparison: image and selected functions differ. A finite provider wave then
requests original refcount_warn_saturate and sort from their real load failures.
Seven actual source-check boot logs retain complete load results; they do not
supply executed-body or separate-native differential credit.

| Cut | Selected | Compiled | Complete load admissions |
|---|---:|---:|---:|
| Initial retained image |4|3|0|
| Existing larger catalogue plus callback |5|4|1|
| Original-source provider wave |7|4|1|

The syscall root retains `CALL64pcrel32: C call requires side effects and a
proved clear direction flag` in its user-read callback. No new KOperation or
assumed direction-flag fact is introduced. The two credential writer graphs
reach the absent refcount_warn_saturate binding; its source file is absent from
the selected retained SDK. The finite original sort join advances the sorting
graph to an actual verifier rejection, `math between mem pointer and register
with unbounded min value is not allowed`. Standalone sort retains a types stop.
These limitations do not justify invented source, pointer ranges, native
forwarders for selected component bodies or weaker verification.

Only the original comparator admits and prepares; no constructor or shared
mutable-writer replacement is credited. The [next shared-interface step](groups-writers-20261019-01-analysis.md)
links it and records136,300 actual callback calls; it adds an execution witness,
not a new linked name or a compiled constructor. Callback admission alone does not make
the sorting component complete. This bounds the constructor attempt and feeds
the exact source/assembly/bounds stops back to the existing pipeline.
[Every final outcome](../../archive/experiments/rt-live/cooperative-recovery-20261019-01-data/constructor-outcomes.csv),
[cut counts](../../archive/experiments/rt-live/cooperative-recovery-20261019-01-data/constructor-scope.csv).

## Identity, controls and replay

The recovery pair reuses the two source-derived mmap objects, native image,
database and unmodified SQLite 3.45.1 shared library from the pushed replay
bundle. The new application uses the public recovery API; no private loader or
function-address configuration is added. The named service checks current-image
admission/entry contracts again. Separate native Linux uses the same L1-enabled
Linux7.1.8#6 image at kernel28f4a530b0, four CPUs,4GiB and TSC, with no target
graphs. This is not a separately built stock-kernel image. The inherited
2,048-subprogram cap differs from upstream256 and is unchanged here.
[Actual recovery inputs](../../archive/experiments/rt-live/cooperative-recovery-20261019-01-data/inputs.csv).
Constructor cuts use the separately retained image71/image72 and frozen compiler
tools from their recorded commands; they do not measure the current gitlink.

Existing ownership/ancestry/capability tests run50:49 pass and one historical
manager-layout input skips. One new compiled-C host control passes for public
API preparation failures, unchanged fd liveness and foreign-owner refusal before
any host BPF dispatch. Its first build lacks libbpf headers; replaying with the
retained runtime SDK fixes that diagnostic. The first workload build also catches
a macro-local variable shadowing its expected-byte array, before any guest.
That build failure and an ensuing missing-plan launch are retained, with no
execution credit. An earlier detached source launch ends without receipts;
the foreground rerun supplies the real source checks reported above.

```sh
unzip results/rt-sqlite-named-20261019-01/inputs.zip -d .
unzip results/rt-cooperative-recovery-20261019-01/inputs.zip -d .
unzip results/rt-groups-writers-20261019-01/inputs.zip -d .
unzip results/rt-cooperative-recovery-20261019-01/outputs.zip -d .
unzip results/rt-groups-writers-20261019-01/outputs.zip -d .
python3 tools/rt.py run --plan .build/rt-distinct-components-image-20261018-01/sqlite-recovery/plan/plan.json \
  --work .build/rt-distinct-components-image-20261018-01/sqlite-recovery/replay \
  --out results/rt-cooperative-recovery-replay --guest-jobs 1
python3 experiments/rt-live/sqlite-named/recovery_analyze.py \
  --raw results/rt-cooperative-recovery-20261019-01 \
  --constructors results/rt-groups-writers-20261019-01 \
  --out archive/experiments/rt-live/cooperative-recovery-20261019-01-data
```

Every key CSV is below1MB. Raw inputs/outputs are retained until analysis and
extracts reach origin/main; completed owned build staging is then retired.

After `110515ec0` and `915aef0b6` reached origin/main, CRC/SHA-checked
archives retain both steps’ exact inputs and raw output. Retire **1,188 owned
regular files,16 owned symlinks /191,851,495 logical bytes**, including the
restored predecessor mmap inputs. Recreating replay inputs from those archives
after retirement reproduces **21 recovery guest-data tables and12 callback
tables byte-for-byte**, with zero compiler/KVM calls. Host-control and source-
boot inventory CSVs remain separate. Both RT SDK roots remain763MiB/1.2GiB;
completed groups-writers,sqlite-recovery and restored sqlite-named trees are
gone. [Combined retirement](../../archive/experiments/rt-live/cooperative-recovery-20261019-01-data/retirement.csv).
