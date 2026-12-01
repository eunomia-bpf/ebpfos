# Drain both retained CPU-local pointers before changing a layout

The compiled complete-entry runtime now runs two actual allocator entries
simultaneously on different KVM CPUs while a third accepted input waits.
Finishing the first call still refuses migration, publication and retirement.
Separate native and eBPF guests match **160 completed inputs, 320 original Linux
allocator calls and 32 complete holder/input observations**. Both calls retain
their actual source pointers until completion. Live BusyBox replacement is zero.

## Target and change

The chosen component remains closure-admitted `pcpu_block_update`, with two
exported test entries per object and the previously compiled 32/40-byte owned
record layouts. Real Linux allocator callers reach this helper on BusyBox paths;
their source context and live entry binding are still open. WK's completed
BusyBox table at this step's start remains 55/1,012, while the next whole-image
admission run is pending. This workstream runs no whole-image batch.

The [previous step](entry-set-percpu-analysis.md) migrated four actual CPU-local
records but retained only one executing source pointer at a time. The new C
orchestration supplies three execution slots and three conserved input records:
two executing actors and one waiting actor. Cold inspection streams all three
slots through the existing compiled runtime primitives. Three actors and four
CPUs are this fixture's reserved population, not product limits or general Linux
holder discovery. Product inventory, migration, loading and ledger primitives
retain their existing interfaces and implementation.

The C++ boundary pins the two source threads to distinct CPUs, launches both
actual syscalls, and keeps the manager on a third CPU so diagnostic holds cannot
prevent the manager's progress. Each source entry acquires its actual typed
per-CPU map pointer once, checks NULL, calls the original Linux subprogram, holds
that pointer, then calls the original subprogram again before returning.
Both roots use the existing private worker. Per-CPU diagnostic stop cells allow
the test to release the first call while retaining the second. A mutex protects
only completed observation/counter writes; it does not serialize source calls.
Diagnostic holds are finite and fail on expiry instead of allowing publication.

The two layout-specific Linux provider objects are byte-identical to the pushed
pair. New hardware/test entry wrappers have different callback context and
hold metadata. No switching lookup, counter, data copy or runtime operation is
added inside the original Linux body. Scalar callback context is copied; owned
Linux records and retained pointers are not copied on calls.

## Executed sequence

Eight trials alternate both source roots and the complete layout graph:

1. Accept and claim inputs for two distinct CPUs, start both old entries, and
   wait until both have completed their first original call and retain pointers.
   Accept a third input in a waiting record. Failed second-entry admission and
   complete replacement loading preserve both pointers and that waiting input.
2. Close affected admission. The complete scan sees both executing holders;
   publication and retirement refuse. The accepted third input cannot enter.
3. Release and join the first source syscall, complete its input once, and clear
   its execution slot. The second syscall remains held in its original version.
   A fresh complete scan returns `EBUSY`; migration begin, publication and
   retirement each refuse. The old binding and descriptors remain live, admission
   remains closed, and the waiting input remains byte-identical.
4. Release and join the second syscall, complete its input once, and clear its
   slot. A fresh complete inspection now permits migration from actual post-drain
   state. Both source returns carry the original version before and after.
5. Exercise the existing one-record copy cancellation, repeated-copy refusal,
   incomplete-copy publication refusals, fourth-record inverse refusal on reverse
   trials, and partial journal publication rollback. These preserve active
   post-drain state and accepted input. Copy all four CPU records with the
   BTF-generated migration, then publish both roots, one type version and the
   actual journal in one epoch.
6. Claim queued input through the new graph, retire the old journal and both old
   descriptors, then finish both queued inputs and 16 BusyBox scalar requests.
   Every accepted input retains its CPU and completes once.

The old layout remains the only callable layout until both users drain and all
copies finish. Inactive copies can remain after cancellation; no active object
is restored from a pre-call snapshot. Records are pointer-free, so this test has
no escaping/interior aliases to rebase. The supplied object and actor inventories
are complete for this fixture; discovery of kernel tasks, interrupts, devices,
hotplug, source callbacks, timers, work and aliases remains open.

During overlapping held entries another actor may legitimately change its own
CPU cell. The report therefore retains full before/after matrices and checks
the returned cell without requiring other cells to stay unchanged during that
interval. All serial entries still require the other three cells byte-identical.
Full matrices at preparation, drain, cancellation and publication agree with the
native oracle, including both calls' completed work.

## KVM evidence

Successful pair: `results/rt-entry-set-concurrent-20261013-04/`. Both controllers
and both BusyBox producers exit zero; all 15 complete differential streams match.

| Observation per guest | Count |
|---|---:|
| Accepted / completed entries | 160 / 160 |
| Original Linux calls | 320 |
| Two-call drains / one-call-still-held refusals | 8 / 24 |
| Complete holder/input observations | 32 |
| Successfully loaded / closed source descriptors | 26 / 26 |
| Failed second-entry loads / publications including bootstrap | 8 / 9 |
| Cancellations / fourth-record inverse refusals | 8 / 4 |
| Partial journal reversals / final inverse refusal | 8 / 1 |
| Incomplete-copy publication / repeated-copy refusals | 56 / 8 |
| Occupied/replay / old acceptance / old completion refusals | 640 / 157 / 314 |
| Full arrival / object / migration / journal observations | 728 / 58 / 44 / 36 |
| Residual targets / unexpected failures | 0 / 0 |

Each holder observation includes all 72 bytes of the three execution slots and
all 144 bytes of the three input records. The waiting record is byte-identical
before and after each individual completion. The first slot clears while the
second still holds the old binding; both clear before migration. `scan.finished`
means inspection completed, including a blocked inspection; `scan.error` is a
validation error. A complete blocked scan returns `EBUSY` with zero validation
error. Actual refusal counters and retained source holders establish the blocked
phase; the report does not equate inspection completion with quiescence.

The compiled manager processes **11,152 instructions**, with the unchanged
1,000,000 work limit. Old/new source roots have 525/526 submitted instructions,
545/546 final kernel slots, six functions and 2,328/2,333 JIT bytes. Actual
original global-body checks and raw logs are retained. Each injected bad second
entry rejects on function-table/subprogram mismatch before opcode decoding;
the successful first descriptor is retained and closed through the compiled
runtime. These are the actual earliest failures, not inferred opcode errors.

Both guests use the same existing four-CPU, 1-GiB L1 Linux 7.1.8 SMP PREEMPT
image, built by Clang/LLD 18.1.3. Image SHA256:
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
The retained project LLVM pipeline compiles the C runtime and source entries;
the libbpf C API performs bootstrap preparation and test transport. Canonical
IR, BTF, headers and image are read in place. Source, generated migration,
contracts, commands, objects and guest/verifier outputs remain compressed.
No compiler pass, native-set entry, KOperation, kernel or verifier change lands.

Filtered native/compiled Linux traces record 8,950/8,940 allocator calls,
including 5,287/5,361 BusyBox calls, with no recorded `LOST`. Those workload calls
are separate from the 320 private component calls. The native differential runs
the original Linux algorithm and its named-field layout adapter in its own guest;
there is no native fallback in the compiled guest's component execution.

## Timings and practical limits

These are separately booted guest observations on a shared host. CSV retains
all samples; no cross-run difference is attributed to an optimization.

| Phase | Native median | Compiled median | Samples |
|---|---:|---:|---:|
| Failed preparation | 30.272119 ms | 17.235598 ms | 8 |
| Complete preparation | 42.985567 ms | 23.898174 ms | 8 |
| Final migration begin | 0.800 us | 3.935 us | 8 |
| Four copies plus three incomplete-publication controls | 5.135 us | 25.3705 us | 8 |
| Whole-domain publication | 1.015 us | 3.805 us | 8 |
| Closed interval through publication | 947.6415 us | 928.521 us | 8 |
| Old journal/descriptor retirement | 205.425 us | 89.587 us | 8 |
| Accepted ordinary entry | 221.425 us | 248.591 us | 128 |

The closed interval includes both held-call completions, all cancellation and
failure controls, observations and copying. Ordinary entry timing includes
pinning, map reads, arrival/target/replay controls, transport and CSV writes;
its compiled maximum is 1.363311 ms. These are not bare-call measurements or a
zero-overhead claim. The original direct subprogram has no switching work.
Independent cross-loaded direct-call patching, real syscall binding, original
caller closure, full Linux holder/effect discovery and physical code/data
reclamation remain open. This finite concurrent test establishes its recorded
cases, not general weak-memory publication or liveness proofs.

## Retained failures and regression

- `results/rt-entry-set-concurrent-20261013-01/`: a local edit script stopped
  after a substring replacement also changed a later declaration. Its incomplete
  build runner was explicitly terminated before any guest launched. Remaining
  edits were completed before the next run; no execution credit.
- `results/rt-entry-set-concurrent-20261013-02/`: host control compilation
  stops on misleading indentation in the conditional diagnostic poll. Corrected
  braces preserve source semantics; no guest launched.
- `results/rt-entry-set-concurrent-20261013-03/`: native setup submits the new
  compiled root, which rejects at 38 processed instructions with `R2 unbounded
  memory access`. Passing the checked CPU selector's stack address to the loop
  callback loses its range on subsequent reload. The corrected entry gives the
  callback a separate context copy and retains the original selector for its
  pointer and stop check. Native controller exits 8, workload cleanup 143; no
  source entry executes and no compiled guest launches. Both repaired variants
  admit and execute in run 04. The existing scalar-range lesson records this
  recurrence; no verifier assumption is added.
- Run 04's `report-diagnostic.log.gz` records two extraction corrections: scan
  completion is distinct from zero blockers, and function trace prints the target
  after its colon. These change only the report, with no execution rerun.

Required regression: `results/rt-entry-set-concurrent-regression-20261013-01/`.
Both separate guests pass the earlier `--percpu` test with 152 entries/304 calls;
all 13 complete streams are byte-identical to pushed
`results/rt-entry-set-percpu-20261013-04/`. Both modes retain real source admission
logs. Raw failed build work is compressed only after this analysis and extracts
are pushed; raw logs remain retained.

```sh
python3 archive/experiments/rt-component-runtime/run_entry_set.py --concurrent \
  --out results/rt-entry-set-concurrent-20261013-04
python3 archive/experiments/rt-component-runtime/run_entry_set.py --percpu \
  --out results/rt-entry-set-concurrent-regression-20261013-01
python3 archive/experiments/rt-component-runtime/extract_entry_set_concurrent.py \
  --run results/rt-entry-set-concurrent-20261013-04 \
  --regression results/rt-entry-set-concurrent-regression-20261013-01 \
  --attempts results/rt-entry-set-concurrent-20261013-01 \
  results/rt-entry-set-concurrent-20261013-02 results/rt-entry-set-concurrent-20261013-03
```

Small committed extracts are `entry-set-concurrent-*.csv`: actual results,
program/admission records, complete holders, conserved inputs, object matrices,
transactions, journals, traces, timings, attempts and regression comparisons.
Every CSV is below 1 MB. Raw runs are untracked and compressed.
