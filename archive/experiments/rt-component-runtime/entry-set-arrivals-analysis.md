# Conserved input across complete-entry layout replacement

The existing compiled arrival protocol now accompanies the complete loaded
allocator entry set, its actual registration journal and generated layout
migration. Separate native/eBPF KVM runs match **152 accepted/completed inputs,
304 original Linux allocator calls and 696 complete arrival observations**.
Loading, cancellation, partial publication and old-descriptor retirement retain
all queued input. Both published entries execute accepted work exactly once in
this measured schedule. Live BusyBox replacement remains zero.

## Component and compiled execution

The target remains the admitted `pcpu_block_update` allocator helper, reached
by real per-CPU allocator callers on BusyBox paths. Its small pointer-free
owned record and already admitted 32/40-byte source variants permit a focused
layout test independently of the unresolved full allocator caller/context
closure. This continues the [complete-entry layout step](entry-set-layout-analysis.md);
it adds no native/eBPF routing bridge, compiler rule, native-set entry,
KOperation, kernel or verifier change, or whole-image run.

Product C [arrival.c](../../runtime/link/compiled/arrival.c) is unchanged. The new
fixture mode compiles it together with the complete-entry loading, execution,
drain, typed selection, journal and migration runtime through the project's
retained LLVM pipeline. The compiled manager uses stock program-load/close
helpers. Python builds, launches and reports; C++ uses libbpf's C API for
bootstrap relocation, source test-run transport and observations. The native
manager is the same C compiled natively in a separately booted guest, and
native source calls use the original Linux algorithm. Its new-layout adapter
projects values to the original record, invokes that unmodified algorithm and
stores them back. It does not use transformed source as its own oracle.

Each component ELF has two actual program roots and the allocator as a direct
subprogram. Both complete source objects are byte-identical to the preceding
layout run; the retained layout-specific providers are also byte-identical to
the earlier admitted allocator pair. No arrival operation occurs inside a
Linux call. All added acceptance, claim, completion and observation work is at
the supplied task entry boundary.

Two stable, 48-byte arrival records hold operation identity, two scalar
arguments, saved acceptance and claimant tokens and disposition. They have no
pointer or partially executed source continuation. The preparation owner supplies
complete entry/object/user membership, disjoint storage, lifetime and entry
context authority. Their shared inventory writer is also the publication and
migration writer. A bound claim reserves the pending execution segment and
claims the exact saved acceptance together. All members of the selected set
have already loaded and passed typed selection before that binding can publish.
The fixture's two records and roots are reserved test resources, not a new
product capacity limit.

## Actual schedule and preservation

Eight trials alternate old/new layouts and the two held entry roots:

1. Accept and claim one input, reserve its execution segment, and start its
   actual old source syscall on another guest thread. The source executes once,
   holds through a finite diagnostic loop, then executes its second source call
   after release. Before/after markers must identify the same version.
2. While that syscall holds live state, accept another input in a separate
   record. Load the next set with a real rejected second entry; preserve the
   earlier successful descriptor for rollback. Discard that failed preparation,
   reload both entries and reject saved old close after numeric FD reuse. The
   waiting record and owned state remain intact throughout loading.
3. Close admission. The held old segment refuses publication and retirement;
   entry of the waiting input returns `EAGAIN`. Release and join the old syscall,
   complete its accepted operation and obtain a fresh complete drain. Completed
   source progress is now the state cancellation must preserve.
4. Begin generated copying under the migration writer. New acceptance defers
   with `EAGAIN` and leaves its target record unchanged. Copy the actual record,
   cancel and preserve the waiting input and post-drain source state. Accept a
   second waiting input after cancellation while admission remains closed.
5. On reverse-layout trials, a nonzero added prefix makes the generated inverse
   refuse `ERANGE` before stores. Abort and retain current/inactive object bytes.
   Damage the second registration predecessor, copy again, and fail partial
   publication. Its actual journal restores both predecessor tuples; both
   waiting inputs remain byte-identical. Saved stale tokens and wrong-set
   commands cannot act on this transaction.
6. Copy again and publish both entries, the one live layout and their journal
   in one epoch. Claim the first waiting input into a new pending segment. The
   changed inventory invalidates the prior old zero scan; a fresh old-version
   scan permits removal of the old journal and both old descriptors without
   changing the new pending claim or the second waiting record.
7. Execute the two queued inputs through entry zero and entry one of the new
   set. Each finishes once. Then accept/claim/execute/complete 16 BusyBox scalar
   requests, alternating entry roots. All requests use the actual retained
   arguments, with no per-call owned-data copy or source-layout lookup.

There are eight held inputs, sixteen queued inputs and 128 workload inputs:
152 operations, each enclosing two original Linux calls. Every operation has a
unique identity, one completion and one retained returned logical value.
Recycled records reject 150 stale acceptance commands and 300 stale completion
commands without changing the current operation or segment. The 608 repeated
acceptance/entry/completion refusals include eight completed-entry attempts
while admission is closed; those return `EAGAIN`, while the corresponding open
completed-record attempts return `EALREADY`. Eight acceptance attempts defer
inside the copying writer. Sixteen parking observations cover closed waiting
input and new claims retained through old-code removal.

BTF-generated migration copies eight named integers from the old 32-byte record
to the new 40-byte record, initializes the added eight-byte prefix to zero and
requires its current value to be zero on reverse. Both typed allocations remain
resident for the one private object, with no escaping aliases. BTF layouts and
complete generated C remain in raw output; the preceding analysis documents
source relayout and type contracts. These finite tests do not prove semantic
identity for arbitrary layout edits, alias discovery or source continuation
handover.

## KVM evidence

Successful raw: `results/rt-entry-set-arrivals-20261013-02/`. Both controller and
BusyBox producer exit zero. Native and compiled complete streams match for
operations, arrival records, source outputs, owned object bytes, set/inventory,
journals, migration transactions and verdicts. Key results per guest:

| Observation | Count |
|---|---:|
| Accepted / completed operations | 152 / 152 |
| Original Linux calls / enclosing entries | 304 / 152 |
| Successful loaded / closed entries | 26 / 26 |
| Real unknown-opcode second-entry refusals | 8 |
| Publications including initial bootstrap | 9 |
| Copied cancellations / partial publication reversals | 8 / 8 |
| Unsupported reverse / stale or wrong-set migration refusals | 4 / 32 |
| Journal removals / repeated inverse refusals | 9 / 9 |
| Failed current inverse retaining both descriptors | 1 |
| Full arrival / object / migration / journal / set states | 696 / 58 / 44 / 36 / 34 |
| Stale acceptance / completion commands | 150 / 300 |
| Residual targets / unexpected failures | 0 / 0 |

The manager processes **10,021 instructions**, with the unchanged 1,000,000
limit. Both roots of the old/new components have 498/500 submitted instructions,
516/518 final kernel slots, four functions and 2,138/2,150 JIT bytes. The stock
verifier expands the diagnostic loop by 18 slots. All 26 valid source loads
and eight real rejections per guest retain logs. The added boundary protocol
changes no submitted source object or source call path.

Both guests use four CPUs, 1 GiB and the existing L1 Linux 7.1.8 SMP PREEMPT
image built by Clang/LLD 18.1.3. Image SHA256:
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
The compiler plugins are restored from the pushed packed-layout run; complete
context, compiler record, source snapshots, objects, generated copy, guest
commands and raw admission logs are compressed under the run. Canonical IR,
BTF, configured headers, image and libbpf archive are read in place.

Filtered actual Linux traces contain 8,029 native / 8,896 compiled allocator
calls, including 5,238 / 5,984 BusyBox calls, with no recorded `LOST`. Those
native kernel workload calls are distinct from the 304 private component source
calls. The workload exercises mount, copy, comparison and unmount while its
scalar requests execute the selected compiled component. This establishes no
live replacement share for the workload's real syscall closures. WK's completed
55/1,012 admitted BusyBox paths remain admission evidence, not live binding.

## Timing and limits

Medians are observed command durations in this pair, including transport and
manager-state reads where applicable. Native/compiled guests run separately on
the shared host. No cross-run difference is attributed to a compiler or runtime
optimization.

| Phase | Native median | Compiled median | Samples |
|---|---:|---:|---:|
| Failed preparation | 14.922760 ms | 10.9822585 ms | 8 |
| Complete replacement preparation | 40.977637 ms | 17.699771 ms | 8 |
| Final migration begin | 0.865 us | 3.890 us | 8 |
| Actual one-object copy | 0.815 us | 3.650 us | 8 |
| Whole-set publication | 1.190 us | 3.795 us | 8 |
| Closed entry through publication | 772.961 us | 525.072 us | 8 |
| Old journal/descriptor retirement | 182.4285 us | 75.013 us | 8 |
| Accepted ordinary entry | 30.5745 us | 88.853 us | 128 |

The closed interval includes the remaining held source work, cancellation,
inverse/publication failure controls, repeated observations and final copy.
Accepted ordinary timings include acceptance/claim/completion, duplicate and
stale controls, target checks, test-run transport and CSV writes; their compiled
maximum is 7.579794 ms. They are not bare-call overhead or a zero-overhead
measurement. Original Linux calls contain no switching lookup, counter or
management operation.

## Failed attempt and regression

`results/rt-entry-set-arrivals-20261013-01/` ran the native guest only. Its 152
operations completed and 304 source calls executed, but eight assertions
expected `EALREADY` for replay while admission was closed. The actual existing
entry gate returned `EAGAIN` first. Controller exit 12 caused the launch cleanup
to terminate the producer (exit 143); no compiled guest ran. The correction
checks the actual closed/open phase and retains the complete record and segment
across refusal. Both source objects are byte-identical between that failed attempt and the
successful pair. The manager instruction sections also match; its BTF/debug
strings name the different per-run generated C path. Runtime semantics, verifier rules and
budgets are unchanged. The first extractor incorrectly required whole manager ELF
bytes to match across run directories. Its instruction sections match exactly;
only `.debug_str`, `.BTF` and `.debug_line_str` differ by the generated C path.
The report now retains that exact distinction and the compressed
`report-diagnostic.json.gz`; no source, object or execution is rerun. This extends the existing
[phase-specific oracle lesson](../../lessons/protocol-oracle-phase-state.md).

The preceding `--layout` differential is rerun under
`results/rt-entry-set-arrivals-regression-20261013-01/`; the extractor requires
both guests to pass and all eight complete source/state/set/journal/migration
streams to equal `results/rt-entry-set-layout-20261013-01/`. Its verdict remains
26 loads/closes, nine publications, 288 source calls and no failures.

[Results](entry-set-arrivals-results.csv), [attempts](entry-set-arrivals-attempts.csv),
[operations](entry-set-arrivals-operations.csv), [source outputs](entry-set-arrivals-cases.csv), [arrivals](entry-set-arrivals-arrivals.csv),
[objects](entry-set-arrivals-state.csv), [sets](entry-set-arrivals-sets.csv),
[journals](entry-set-arrivals-effects.csv), [transactions](entry-set-arrivals-migrations.csv),
[admission](entry-set-arrivals-verifier.csv), [programs](entry-set-arrivals-programs.csv),
[timings](entry-set-arrivals-timings.csv), [medians](entry-set-arrivals-measurements.csv),
[traces](entry-set-arrivals-trace.csv), [source comparison](entry-set-arrivals-metadata.csv),
[schema](entry-set-arrivals-schema.csv), [context](entry-set-arrivals-context.csv)
and [regression](entry-set-arrivals-regression.csv) retain small committed data.
Every CSV is at most 1 MB. Expanded successful work is archived automatically;
failed work is compressed after this analysis/extract is pushed. Raw output is
retained. General task/CPU/interrupt/producer and object/alias discovery, actual
per-CPU placement, source callback/timer/work registration, independent direct
call patching, physical reclamation and live BusyBox caller binding remain open.

```sh
python3 archive/experiments/rt-component-runtime/run_entry_set.py --arrivals --out results/NEW-ARRIVAL-RUN
python3 archive/experiments/rt-component-runtime/run_entry_set.py --layout --out results/NEW-REGRESSION-RUN
python3 archive/experiments/rt-component-runtime/extract_entry_set_arrivals.py \
  --run results/NEW-ARRIVAL-RUN --failed results/rt-entry-set-arrivals-20261013-01 \
  --regression results/NEW-REGRESSION-RUN
```
