# Actual timer retry loops become admitted compiled steps

The saved `hrtimer_active` body rejects on stock Linux before a numeric
work limit. Cutting both backedges produces admitted, acyclic functions;
native execution of those transformed LLVM bodies preserves the source's
answer and read trace in the staged cases. This answers a compiler question
left open by the [hand-written timer phases](../hrtimer-retry-steps/README.md)
and [scalar-only core block cuts](../../../../../../experiments/proto/archive/loops/core-verifier-loop-cuts/README.md).
It supplies one scoped admission result, not a whole-image gain.

## Setup and transformation

Raw: `results/proto-hrtimer-compiled-steps-20261011/`. The selected input is
recovered from the retained
`results/proto-core-verifier-loop-cuts-20261010/hrtimer_active-original-ir.gz`:
a command header followed by the prepared LLVM body from that prototype's
saved `181917Z` compiler. This run assembles that small selected module with
LLVM 18.1.3, retaining its four real memory-read helpers. It reuses the saved
compiler binary at `results/proto-bitmap-word-loop-20261011/driver.gz` to
create the load fixture. Both inputs are copied into this raw record in
compressed form. This is a historical selected input, not a fresh WK row or
compilation from today's shared working tree.

[shape.cpp](shape.cpp) clones the original i1-returning function into a new
u64-status function and demotes cross-block SSA values and PHIs to record
cells. A second demotion carries newly inserted PHI loads across nested
resumption points. It redirects the two source backedges to pending returns;
resumption dispatches to their original headers. Original exits write the
Boolean answer and completed phase. Status 0 means pending, 1 completed,
and 2 invalid phase or NULL record. There is no numeric source attempt cap.
Fresh phase 0 captures the encoded timer argument once. Phase 1 selects a
base again after failed validation; phase 2 continues polling the already
selected base. Phase 3 is sticky completion. Groups of four/sixteen are
ordinary compiled calls with early completion, not a bytecode interpreter.
The step retains the original read helpers, volatile widths and empty-asm
memory barriers. Nothing changes stock analysis or budgets.

The record has 15 u64 cells/120 bytes: four fixed cells (one unused reserved
cell) and eleven conservative spills, including duplicate captured values.
[state-fields.csv](state-fields.csv) describes the inspected emitted cells;
[state.csv](state.csv) gives compiler counts. This is an unoptimized compiler
transport measurement, rather than the earlier hand-written logical tuple's
24-byte lower bound. [layout.csv](layout.csv) records emitted layouts:
timer size 80, base size 64, base/queued offsets 48/56 and sequence/running
offsets 16/32. Only those fields are touched in the private fixtures.

All three guests use `-enable-kvm`, four CPUs and 4 GiB, booting the canonical
image in place. [guests.csv](guests.csv) records Linux 7.1.8 #10 SMP PREEMPT,
QEMU command paths and exact raw serial streams. Clang/LLVM 18.1.3, QEMU
8.2.2, frozen loader sources and binaries, input/outputs and commands remain
in the compressed raw directories. BPF code generation uses `bpfel` v3;
the loader uses the libbpf C API. Native execution is userspace C++ plus
native machine code compiled from the saved LLVM bodies inside KVM.

## Stock admission

[admission.csv](admission.csv), raw `attempt-2/loads/`, gives four loads:

| Variant | Loaded instruction slots | Processed instructions | Total/peak states | Result |
|---|---:|---:|---:|---|
| Original | 86 | 78 | 7/7 | infinite loop at instruction 14 |
| Step | 134 | 173 | 15/15 | admitted |
| Four-step caller | 149 | 188 | 17/17 | admitted |
| Sixteen-step caller | 197 | 236 | 23/23 | admitted |

The logged limit is 1,000,000 processed instructions. The original's first
stop is the repeated loop state; another CPU's sequence/base update is not
a scalar progress proof. Both source loops are gone from the submitted
step. [named-checks.csv](named-checks.csv) retains independent safety verdicts
for the named step, four read helpers, and each group where present. The
loader reports 6/7/7 BTF globals including the entry; independent named
checks number 5/6/6. The successful load return code is 0; recorded errno 22
is stale diagnostic state and is not a failed load.

[functions.csv](functions.csv) gives emitted bodies: original 74 instruction
slots and 24 stack bytes, step 120 slots and zero stack bytes, group callers
15/63 slots and zero stack bytes. The step has 15 static memory-load and 18
static memory-store sites, excluding the four two-slot read helpers. These
are code-size/stack costs, not executed spill counts or re-entry cycles.
The nullable record is explicitly checked before dereference. BTF linkage
and verifier argument diagnostics are in [btf.csv](btf.csv) and
[diagnostics.csv](diagnostics.csv).

## Executed source comparisons and discriminating failures

[scenarios.csv](scenarios.csv) describes ten schedules, each with holds
1/17/65/257 and groups 1/4/16: 120 cases. They cover stable inactive/queued/
running states, delayed even sequence, timer-base change during the old
base's odd wait, sequence-validation retry, base-validation retry, and a
queued result that returns before validation. The observer stages writes
immediately before actual source reads; it records exact address, returned
value and width. The saved source and transformed bodies run separately on
the same private allocations reset to the same schedule. A simple expected
answer also agrees in every case. Instrumentation removes native purity/
capture promises that would contradict the observation hooks; BPF objects
contain no hooks.

[cases.csv](cases.csv), [summary.csv](summary.csv), raw
`attempt-3/native/0.csv.gz`, record zero answer/read/phase/NULL/canary errors.
Every pending return copies the record into a different live allocation,
clears its old allocation, and resumes at the new address. Across 1,772
pending returns, zero relocation errors occur. The groups produce
1,352/336/84 pending returns; eight outer retries occur in the one-step
cases, and 1,764 pending returns retain the inner odd wait. Maximum calls
are 257/65/17. Each group column observes the same 1,568 source reads over
its forty cases. Completion and invalid-phase calls make no further reads
or record changes; NULL records return status 2 without a read.

All 120 negative controls also finish, but resetting phase to fresh after
every pending return gives nine wrong answers and 36 differing traces.
The wrong answers are the base-change-during-odd-wait cases with holds
17/65/257 in all three groups: the source still sees its old running base,
whereas restarting selects the new inactive base. This is an observed
counterexample to fresh-call re-entry, not an installed compiler rule.
In 35 cases the first group is pending and eventual completion is true;
reporting pending as false would disagree with that measured result.

[permanent-odd.csv](permanent-odd.csv), raw
`attempt-3/native/permanent-odd.csv.gz`, holds the selected sequence odd for
64 groups. All three remain status 0/phase 2 with the answer sentinel
untouched, after 65/257/1,025 sequence reads. The original infinite reader
is deliberately not executed on this schedule. This finite observation
shows no fabricated answer at the tested boundary; it proves no eventual
writer progress or termination.

## Attempts, scope and remaining work

[attempts.csv](attempts.csv) cites every attempt. Attempt 1 fails a host build:
LLVM 18 has no `CloneFunctionChangeType::NoModuleLevelChanges`; the local
argument-only map uses its actual `LocalChangesOnly` enum. No guest ran.
Attempt 2 runs the 120 native cases plus three permanent-odd controls, then
four stock loads. Attempt 3 adds negative-control status/call reporting and
reruns only native comparisons. [earlier-cases.csv](earlier-cases.csv) retains
attempt 2; all its existing columns match attempt 3.
[unchanged-stock-objects.csv](unchanged-stock-objects.csv) records that all
four BPF objects are byte-identical between the two attempts. Compressed
logs, source freezes and complete own-work archives retain failures as well
as successes. Raw is retained after publication; adjacent key CSVs are each
below 1 MB.

The test does not enqueue a timer, run concurrent writers, measure kernel
CPU/preempt/IRQ retention, or execute BPF entries. Admission retains the
saved helper ABI's untrusted-address direct reads; encoded pointer cells
are not evidence of typed store authority, lifetime or dereference rights.
Source memory ordering across real writers and a legal same-context compiled
runtime remain obligations. No new verifier extension, native product
fallback, timing claim, whole-image batch or WK count change is included.
The useful critical-path result is that actual writer-dependent nested
loops can be partitioned into stock-admitted compiler output while the
measured source behavior requires retaining selected state and pending.
