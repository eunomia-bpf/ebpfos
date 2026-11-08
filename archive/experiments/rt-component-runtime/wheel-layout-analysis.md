# Timer-wheel owned layout migration and rollback

The compiled runtime migrates the timer-wheel component's retained record
between 16 and 24 bytes and publishes its type and both registered entries in
one quiescent epoch. Separate native/eBPF KVM runs match every source result,
complete control snapshot, effect record and migration byte snapshot. Each
layout guest runs 160 original Linux calls, eight held switches, eight
cancellations, eight partial publication rollbacks and four refused reverse
copies. The preceding wheel workflow and both original provider executables
remain unchanged. This completes the layout step for this private component;
live Linux timer routing remains open.

## State, source and compilation

The selected original is still `calc_wheel_index`, WK `184705Z` row 6291,
compiled/admitted/closure-complete with five canonical BusyBox trace calls.
[The preceding selection analysis](wheel-component-analysis.md) records its
real `internal_add_timer` and `__mod_timer` callers and their remaining closure.
The retained 7,072-byte selected input is reused from
`results/rt-wheel-component-20261013-04/source-input.bc.gz`; the native original
is separately selected from canonical IR. No whole-image preparation, batch,
canonical IR/BTF copy or image copy occurs.

The old owned type has `bucket_expiry` at offset 0 and signed `index` at 8;
the new type has an unsigned `reserved` field at 0 and those fields at 8/16.
The added field's declared semantic default is zero. The preserved abstract
state is the complete `(bucket_expiry, index)` pair. The complete inventory in
this fixture is one pointer-free record; its inactive storage has a distinct
map. Both maps stay resident after code retirement, including cancellation.

The original Linux function takes two unsigned scalars and an unsigned scalar
output pointer. It knows no enclosing owned record. Its C ABI export and source
body therefore stay unchanged; the component entries compile their field
addresses and stores against their actual old/new C layouts. The stable 48-byte
request returns the same two scalar values. There is no source-function relayout
or handwritten replacement of its wheel calculation.

The existing C++ `typed_migration.cpp` reads both actual BTF layouts and emits
forward/reverse C copies with extent/offset assertions. Forward copies preserve
both full-width fields and initialize `reserved=0`. Reverse copying checks the
reserved default before **any** destination store. BTF establishes the layouts
and correspondence; the zero-default declaration supplies the addition's
semantic policy. Actual component BTF type versions match the generated plan;
the request/prototype remain equal while owned-layout contracts differ.
[Migration](wheel-layout-migration.csv), [contracts](wheel-layout-contracts.csv).

The existing C runtime implements loading, selection, execution holders,
registration ledgers, migration claims, publication, abort and release. The
new storage dispatcher and generated migration are C compiled through the same
project passes into the admitted manager. Each version is one BPF object with
four function records: source implementation, its compiler-generated C export,
component entry and diagnostic hold callback. The source call is a direct
subprogram call; there is no version lookup or migration check in that call.
C++ uses libbpf's C API for ELF preparation and finite-test observations; Python
orchestrates and extracts evidence. No new kernel primitive, KOperation,
verifier rule/budget, interpreter, JIT or code cache is built.

## Quiescence, failure and retry

BusyBox's unchanged FIFO producer supplies 128 ordinary requests. Inputs cover
all nine wheel levels, overdue timers, distant expiry limits, the sign-bit
difference and unsigned clock wrap. Each of eight trials holds an old entry
after its original source writes, on CPU `trial % 4`. The candidate is prepared
before entries close. Drain, migration and old-code release refuse while the
old holder exists, and the closed second entry refuses new execution. Actual
return clears the holder before migration begins.

An inverse-record mismatch first refuses removal without changing either
registration or owned value or closing its descriptor. The old binding reopens
and an actual source call completes. After a fresh drain, every generated copy
starts with poisoned inactive storage (`a5` for 24 bytes, `5a` for 16 bytes).
Incomplete inventories, wrong candidates, stale tokens and wrong ordinals refuse
before object access. Cancellation after a complete copy preserves the active
object and old routes; repeating that cancellation refuses a stale token.
The old binding then reopens and executes a new source input. The successful
retry must copy this **current** result, rather than the earlier canceled copy.

A stale second registration makes publication fail after the first registration
was applied. Compiled rollback reverses the first, leaves both old routes
closed and intact, returns the candidate to prepared state and preserves the
active object. Fresh selection/drain and another generated copy then publish
both entries with the same migration token, code handle and incarnation. A new
source call executes wholly in the new version; releasing the old descriptor
preserves the new result. Four reverse trials inject a nonzero reserved prefix:
`ERANGE` occurs before stores, both complete objects remain unchanged, and abort
preserves the old registration. The diagnostic restores only that reserved word
before retry. Final removal applies both inverses and clears code references.

Each layout guest records 9 loads, 9 closes, 9 publications, 160 source calls,
126 expected refusals, 8 partial rollbacks, 9 inverse refusals and zero failures.
There are 111 complete control/migration states, 444 effect rows and 320 entry/
return records for 160 distinct tickets. Slot 0 executes 72 calls; slot 1 executes
88. All 144 ordinary, held and new-version source cases match the preceding
wheel step; the 16 additional calls exercise recovery through the old binding.
[Cases](wheel-layout-cases.csv), [owners](wheel-layout-ownership.csv),
[effects](wheel-layout-effects.csv), [entries](wheel-layout-entries.csv),
[full storage](wheel-layout-migrations.csv), [held calls](wheel-layout-held.csv).

## Execution and evidence

Primary raw evidence is `results/rt-wheel-layout-20261013-03` and
`results/rt-wheel-layout-regression-20261013-03`. Each runs native Linux source
and compiled eBPF in **separate** KVM guests on L1 Linux 7.1.8 #6 SMP PREEMPT,
Clang/LLD 18.1.3, four guest CPUs and 1 GiB. Image
`.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage` has SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
The compiler comes from `results/rt-vm-registered-direct-20261013-02`, with all
selected plugins/stages retained in `compiler-record.json.gz`. Native source
selection, actual emitted objects/IR, generated C, BTF schema, contracts,
command logs, verifier logs, guest consoles and work archives stay compressed.
[Context](wheel-layout-context.csv), [programs](wheel-layout-programs.csv),
[verifier](wheel-layout-verifier.csv), [verdicts](wheel-layout-results.csv).

The first successful pair and regression pair remain in
`results/rt-wheel-layout-20261013-02` and
`results/rt-wheel-layout-regression-20261013-02`. Their native wrapper build
warned about redefining the externally renamed owned symbol; a dedicated
`RT_WHEEL_OWNED` macro removes that warning. One blank line's trailing spaces
were also removed. Fresh final pairs retain unchanged complete histories and
all five layout executables, while the preceding wheel's five executables and
six complete histories still match its retained baseline. Final C/C++ snapshots
match the committed source. Eight guests pass in total; no failed guest is
omitted. Two initial host attempts (`rt-wheel-layout-20261013-01` and
`rt-wheel-layout-regression-20261013-01`) reference a nonexistent
`source-input.bc.gz` in the earlier failed wheel run and stop before any
compilation or KVM; reruns use the retained successful selection. Their original
failures and snapshots remain compressed. [Attempts](wheel-layout-attempts.csv).

The differential extractor checks full native/eBPF streams; whole preceding
streams; actual generated-field offsets/default/refusal order; actual type
versions; every full storage image; common original source cases; both unchanged
provider executables; final/first histories and executables; and the unchanged
BusyBox producer. All 45 comparisons pass; the sixteen CSVs are each below 1 MB.
[Differential comparisons](wheel-layout-differential.csv).

Timings measure the finite test transport, host clock and guest scheduling.
Publication ends before timing CSV output. The closed-to-publication interval
includes deliberately failed publication, observations, fresh selection and
retry copying; it is not an uninterrupted successful-switch latency. Ordinary
call timings exclude the surrounding manager's entry/return operations but
include `BPF_PROG_TEST_RUN` transport in the compiled arm. They establish no
native/eBPF ranking or isolated ordinary-call overhead. Raw nanoseconds remain
in [timings](wheel-layout-timings.csv); medians below are microseconds.

| Operation | Separate native | Compiled eBPF |
|---|---:|---:|
| Prepare and load | 44365.7150 | 70545.0850 |
| Publish | 1.8550 | 12.2930 |
| Successful retry copy | 1.4600 | 6.7870 |
| Canceled copy | 1.5600 | 7.0010 |
| Copy before failed publication | 1.4850 | 6.7570 |
| Closed through failure/retry/publication | 297.3665 | 677.4340 |
| Retire old code | 77.2520 | 87.6450 |
| Ordinary call transport | 1.0550 | 2.2700 |


The BusyBox kernel function traces are native activity in the host Linux of each
guest; they do not show source execution entering the private replacement.
[Trace counts](wheel-layout-trace.csv). The privately exercised BusyBox-path
original count stays four, live replaced BusyBox functions stay zero, and WK's
60/1,012 report (target 810, gap 750) is unchanged by this runtime test.

## Remaining closure and reproduction

Quiescence here covers both private entries and their one owned object. It does
not discover or republish every real Linux timer queue, object alias, timer/work
producer, suspended frame or caller. Those inventories, input handover for this
component, live BusyBox entry routing, the complete bootstrap/runtime replacement
closure and physical storage reclamation remain open. The observed finite
histories are differential checks, not a proof for arbitrary timer workloads.

```sh
python3 archive/experiments/rt-component-runtime/run_time.py --wheel --layout --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-wheel-layout-new
python3 archive/experiments/rt-component-runtime/run_time.py --wheel --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-wheel-layout-regression-new
python3 archive/experiments/rt-component-runtime/extract_wheel_layout.py --run results/rt-wheel-layout-new --regression results/rt-wheel-layout-regression-new
```

The retained measurement also uses `--first results/rt-wheel-layout-20261013-02`,
`--first-regression results/rt-wheel-layout-regression-20261013-02`, and
`--attempts results/rt-wheel-layout-20261013-01 results/rt-wheel-layout-regression-20261013-01`.
