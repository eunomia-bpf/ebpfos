# Counter reconciliation after failed replacement publication

The native KVM run `results/px1-rollback-counter-copyback-20261010a/` executed
[probe.c](probe.c). It demonstrates two distinct failures: copying or storing
a merged snapshot can lose a completed update, and repairing the final count
can leave caller observations different from a single-counter history. The
adjacent [measurements.csv](measurements.csv) contains 96 cases, the module
result and separately labeled derived totals (98 records, 26,583 bytes).
[extract.py](extract.py) checks every case's values, recorded replay, reference
counts, event order and intervals against its controlled operation sequence.
All 44-field numeric rows were intact; extraction repaired no raw data.

## One concrete rollback contract

The question is whether a rollback can retain both completed additions on a
logical shared counter after they have operated on different allocations.
This is an explicit experimental contract, not a claim that Linux treats
separate native objects as one object. To measure the requested history,
each case first runs a separate native `atomic64_t` initialized to 100:
`atomic64_add_return(new_delta)`, then `atomic64_add_return(old_delta)`.
It records both returns and the final value. The actual two-object fixture
orders its additions the same way using completions.

The fixture allocates generation 1 and generation 2 objects with the same
native layout: reference count, generation and atomic 64-bit counter. It
copies 100 into the replacement before any updates. Each object starts with
one controller-owned reference; the old reference is reserved across rollback.
An RCU owner pointer initially names generation 1. Two actual kernel threads
take references using `refcount_inc_not_zero` under `rcu_read_lock` and then
leave RCU. The first acquires before publication and retains generation 1;
the second acquires after publication and retains generation 2. Neither
reloads its reference. Both wait on completion gates outside RCU.

The replacement thread adds 3 or 11 and returns its updated value. Only after
that completion does the old thread add 7 or 19. The old update is placed
before the reconciliation snapshot (`phase=0`), after snapshot and before
merge (`phase=1`), or after merge (`phase=2`). These deterministic interleavings
are native operations on separate threads, not a scheduler stress test.
Each atomic read/store is indivisible; a read followed by a later store still
has a window in which another thread can update the counter.

Failure is injected by reconciling with one of four deliberately chosen
policies and restoring the owner to generation 1. With `old_snapshot` and
`new_snapshot` recorded, they are:

| Method | Policy | Operation on old counter |
| ---: | --- | --- |
| 0 | Discard replacement changes | Leave old counter alone |
| 1 | Copy replacement value | Atomic store of `new_snapshot` |
| 2 | Merge delta using snapshot | Atomic store of `old_snapshot + new_snapshot - 100` |
| 3 | Merge delta atomically | Atomic add of `new_snapshot - 100` |

The controller restores the pointer with `rcu_assign_pointer`, waits for
`synchronize_rcu`, records the final old value and reference counts, then
releases its replacement staging reference. Both writers retain references
until a common `complete_all` release gate opens. Joining both threads with
`kthread_stop_put` releases those references. Finally the controller clears
the owner, waits a cleanup RCU grace period and releases the old reserve.
No storage is accessed after free. Destruction records the counter value
immediately before native `kfree`.

The matrix is four methods × three placements × two old increments × two
replacement increments × two repeats: 96 cases. No BTF layout conversion,
actual component replacement or Linux migration API is involved. This isolates
reconciliation after a visible candidate has acquired external users.

## Measured state and returns

Each method ran 24 cases, eight per placement. Every owner returned to
generation 1. Every case measured old and replacement reference counts 2/2
after the first grace period. Dropping the staging reference left the
replacement live at count 1 in all 96 cases. After both joins, the old count
was 1; both objects were eventually destroyed exactly once. Every generation
check and error counter matched the fixture's expectation.

| Policy | Final matches, phase 0 | Phase 1 | Phase 2 | Total / 24 | Old return matches / 24 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Discard | 0 | 0 | 0 | 0 | 0 |
| Copy replacement value | 0 | 0 | 8 | 8 | 8 |
| Snapshot delta merge | 8 | 0 | 8 | 16 | 8 |
| Atomic delta merge | 8 | 8 | 8 | 24 | 8 |

Discard omitted the replacement's increment in all 24 cases. Copying back
overwrote an already completed old increment in phases 0 and 1 (16 cases).
Snapshot delta merge retained an old increment seen in the snapshot but lost
one performed after that snapshot (eight phase-1 cases). Atomic delta merge
retained both increments in all three placements. Overall 48 final counts
matched the replay and 48 did not: 24 lacked the replacement increment and
24 lacked the old increment. Missing increments summed to 480.

For `old_delta=7` and `new_delta=3`, the native replay returns 103 and 110,
ending at 110. Representative first-repeat rows are:

| CSV index | Policy | Placement | Old snapshot | Old value before merge | After merge | Final | Old caller return |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 24 | Copy replacement | Before snapshot | 107 | 107 | 103 | 103 | 107 |
| 56 | Snapshot delta | Between snapshot and merge | 100 | 107 | 103 | 103 | 107 |
| 80 | Atomic delta | Between snapshot and merge | 100 | 107 | 110 | 110 | 107 |
| 88 | Atomic delta | After merge | 100 | 100 | 103 | 110 | 110 |

Row 80 restores the requested final count while retaining the old caller's
already returned 107 instead of the replay's 110. In phases 0 and 1, that
caller updates an old counter that never observed the replacement increment
before its operation. Later reconciliation cannot change that return.
All 96 replacement returns matched the replay; only 24 old returns matched.
Twenty-four cases matched final state but differed in an old return: eight
snapshot-merge phase-0 cases and 16 atomic-merge phase-0/1 cases. Only the
24 phase-2 cases with a merge matched both final value and both returns.

The module reported `cases=96 status=pass`, and successful removal preceded
`PX1_EXIT=0` and guest poweroff. Passing checks include the deliberate
counterexamples. They do not mean that all 96 policies preserved both updates.

## Intervals and limits

`merge_ns` surrounds only the selected merge body after any phase-1 old update
has completed. It excludes snapshot reads, completion handoffs, thread joins,
pointer rollback and the RCU wait. Method 0 measures an empty branch between
two timestamp reads. There is no baseline subtraction.

| Policy | Samples | Merge minimum ns | Merge maximum ns |
| --- | ---: | ---: | ---: |
| Discard | 24 | 40 | 200 |
| Copy replacement value | 24 | 40 | 660 |
| Snapshot delta merge | 24 | 40 | 210 |
| Atomic delta merge | 24 | 30 | 230 |

The first `synchronize_rcu` intervals were 3.460180–14.679290 ms across 96
cases. The cleanup grace period is excluded. These tiny instrumented merge
samples and controlled grace waits are descriptive; they do not rank policies
by performance or predict ordinary-call overhead or production switch latency.

Only addition on a counter with a known base is studied. No assignment,
overflow, alias discovery, concurrent replacement-counter writer, code
retirement, eBPF compilation or verifier admission is tested. The successful
atomic delta control is specific to additive final-state reconciliation; it
does not prove a general field merge or restore the original operation trace.
Linux's native returns on the separate allocations are valid. The observed
differences show limits of imposing one shared history after those allocations
have already exposed effects.

## Raw record and environment

The first build and first KVM run succeeded. The unchanged
[small runner](../rcu-function-switch/run.py) built this native module using
the existing kernel build, booted the existing image in place with
`-enable-kvm -cpu host -smp 4 -m 512`, and used a small temporary initramfs.
No canonical image, IR or BTF was copied; no whole-image batch ran.
The guest identified Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP
PREEMPT_DYNAMIC, built 2026-10-03 23:25:12 UTC. The recorded toolchain was GCC
13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), GNU ld 2.42 and QEMU 8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18).

The console switched to `kvm-clock` at 1.406153 s and reported a watchdog
remote CPU 1 read timeout at 2.266667 s, with no subsequent clock-source
switch. There was no WARNING, Oops or kernel BUG. Loading the native
out-of-tree diagnostic module tainted the guest.

Raw remains compressed and untracked under
`results/px1-rollback-counter-copyback-20261010a/`: `console.log.gz`,
`build.log.gz`, `commands.json.gz`, `compiler-qemu.txt.gz` and `summary.txt.gz`,
totaling 25,797 bytes. Commands and summary were compressed losslessly after
the run. Temporary build/initramfs files were removed by the runner. This
analysis and its adjacent CSV are published before raw deletion; raw is retained.

## What it teaches

The preceding [escaped-reference prototype](../rollback-published-reference/README.md)
showed that pointer rollback and a grace period do not revoke a candidate
reference. Here both old and candidate references have performed completed
updates before rollback. Copyback must account for both histories and for
the interval between its reads and stores. Even successful additive final-state
reconciliation leaves earlier caller observations in place. A component runtime
needs a defined publication/rollback contract for those effects; scalar copying
or atomic access alone does not supply one. See the
[lesson](../../../../../archive/lessons/px1-rollback-counter-copyback.md).
