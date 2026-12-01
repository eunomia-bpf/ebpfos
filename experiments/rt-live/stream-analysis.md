# Incremental on-demand scheduler linking, October 16

**Functions linked in place: kernel/sched135, peak135 active together.**
The count is unchanged. Three successive ready snapshots publish64,61,10 new
bindings, reaching64→125→135 without removing earlier bindings or waiting for
the module. Three actual load refusals remain native. Other image modules
are not rerun. Per-call costs and per-function result/state differentials
remain unmeasured; the maintainer stopped new timing studies.

Raw: `results/rt-stream-20261016-01/`. Extract with
`stream_review.py --run RAW --out EXTRACTS`.
[Module counts](../../archive/experiments/rt-live/stream-data/modules.csv), [per-function outcomes and empty cost
cells](stream-data/functions.csv), [guest outcomes](../../archive/experiments/rt-live/stream-data/arms.csv),
[publication progress](../../archive/experiments/rt-live/stream-data/progress.csv), [entry bytes](../../archive/experiments/rt-live/stream-data/entry-bytes.csv),
[cold journals](../../archive/experiments/rt-live/stream-data/journals.csv), [BusyBox comparisons](../../archive/experiments/rt-live/stream-data/workload.csv),
[actual JIT root extents](../../archive/experiments/rt-live/stream-data/jit-roots.csv), and
[producer control](../../archive/experiments/rt-live/stream-data/producer.csv) retain the key observations.

The preceding controller consumed one ready snapshot and ended. It now accepts
`--complete=PATH`, watches atomic snapshots until the producer completes, and
publishes every currently ready new function at each switch point. Resident
symbols are skipped in overlapping snapshots. Unchanged failed artifacts are
not retried. Each wave owns an independent existing direct-entry journal, so
later preparation or publication does not replace an earlier wave's descriptor.
This step appends new symbols, not changed artifacts for already resident
symbols. `--batch-size=N` bounds a journal; the default derives from the manifest.
No function-specific adapter, name list or permissions are added.

The producer publishes an initial empty snapshot, removes stale completion,
and creates completion only after the final atomic rename. Its previous final
write truncated the visible manifest; that write now uses the same atomic
rename as intermediate snapshots. A real two-source preparation control
observes0/1/2 completed records across1,385 reads, zero malformed JSON, and exact
executable-section/field-table equality with the preceding published objects.
That host control is not source-function execution evidence.

Seven four-CPU KVM runs cover the two-wave trial, separate native Linux, initial
full positive/failure controls, and two final full positive/failure runs (seven
guests total). The primary final runs use the same retained138 independent
objects, native contracts, field tables and unchanged cold-link kernel image
as [the preceding step](ondemand-analysis.md). The native oracle is run
separately; its scheduler machine bodies remain the original Linux bodies.
The initial test feeder advanced by successful-link count. The final feeder
advances after64 and128 objects have verdicts, regardless of admission results,
then publishes the final234-record snapshot and completion. Thus the three
refusals in the second snapshot cannot hold up the third. These snapshots are
a deterministic replay of retained source completions; the KVM run does not
claim simultaneous compiler execution inside the guest.

In both final runs, all135 independent program pairs load, pass cold contracts
and bind. The other three objects reject as before: nullable trusted arguments
in `print_dl_stats`/`print_rt_stats`, and pointer-containing `rq` passed to
`__update_idle_core` from `set_next_task_idle`. They are admission failures,
not differentials and not permission to relax verification. The remaining96
source preparation/entry-site outcomes are unchanged from the preceding step.

Before each publication, a deliberately invalid final export must refuse.
All earlier waves' entry bytes are checked immediately afterward (189 checks
per full run). After publication every active entry is checked, then each wave
updates to its independently loaded second version. All135 remain active
through these sequential version updates. Reverse rollback restores135 original
16-byte prefixes and checks that still-active earlier waves stay installed.
There are1,242 matching entry-byte observations per final run, zero controller
errors, and270 actual JIT dumps with export extents per run. The extract decodes
each installed `e9 rel32` and compares its destination to the queried JIT
address, independently of the controller's `matched` column.

The final positive run completes20 BusyBox workload blocks, including two
started after the full135-function cohort and version checks. Each completed
block matches the separate native run's output: CPU3 offline/online, eight RR
workers, nine interval checks and console/file operations. The forced-failure
run completes15 matching blocks, then kills the active workload and rolls back
all three waves. Its139-byte incomplete tail remains raw and gets no completed
block credit. Phase0 in workload delimiters means the final cohort has not yet
been confirmed; it does not mean no functions are linked. This bounded output
comparison does not establish that all135 bound functions executed, nor supply
per-function state/result differentials.

Ordinary source calls retain the existing one-jump binding path into native
stock-JIT function code. The polling, admission, journaling, version checks,
locks, counters and inspections run only in the cold controller. No framework
lock, atomic, lookup, ticket, counter or BPF invocation gate is added to a source
call. Native and compiled callers reach that same native entry. This does not
claim every caller's instruction is retargeted, zero whole-body overhead, or
removal of normal JIT prologues/spills/boundary calls. No timing study is run;
all median/tail cells stay empty.

Publication retains the preceding synchronized text-poke batch followed by a
stop-machine completion point. Old compiled graphs remain resident because
stopped CPUs do not establish that suspended old frames have returned. This
experiment checks binding rollback with unchanged Linux layouts, not source
effect reversal, simultaneous instruction replacement, or physical retirement.
No kernel changes, new KOperations, verifier changes, raised budgets or
whole-image eBPF batch are part of this step.

Reproduce with `entry_build.py --independent --sites FUNCTIONS --work BUILD
--out LOGS`, then run `controller MANIFEST MANAGER_OBJECT compiled
--complete=COMPLETION` in the recorded KVM transport. Final source/launch receipts
are under raw `final-sources/`; the earlier control sources stay under `sources/`.
