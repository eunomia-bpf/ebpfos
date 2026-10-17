# Caller cuts still leave the callee's proof burden

Cutting the actual caller's two loops leaves this selected closure rejected
by the stock jump-sequence limit. LLVM-inlining its actual allocation callee,
then cutting all four source backedges, admits the combined step and two
ordinary call groups. Native LLVM builds preserve the caller's final answer
and observed reads on 6,720 comparisons. This extends the
[allocation-callee experiment](../../loops/zone-compiled-steps/analysis.md) to an actual
caller; it does not implement separately resumable callee frames.

## Inputs, compiler and KVM runs

Raw root: `results/proto-pgdat-inlined-steps-20261011/`. Each attempt retains
compressed commands, source freezes and an own-work archive. The selected
input is
`results/proto-core-verifier-loop-cuts-20261010/pgdat_balanced-original-real-callee-ir.gz`,
the prior experiment's linked original caller plus actual `__zone_watermark_ok`
LLVM body, before the load driver. The historical saved compiler cohort was
`181917Z`; this is not a compile from today's edited tree or a fresh WK row.
The driver is retained at
`results/proto-bitmap-word-loop-20261011/driver.gz`. The runner freezes both
inputs in each attempt and reads canonical BTF and the boot image in place.
It never reads or copies the whole canonical IR.

Clang/LLVM 18.1.3 builds the C++ transformation and emits BPF v3 objects;
QEMU 8.2.2 boots stock Linux 7.1.8 #10 SMP PREEMPT. [guests.csv](guests.csv)
cites three completed real `-enable-kvm` guests, each four vCPUs/4 GiB: one
native comparison, two compact original/caller-only loads, then three
detailed combined loads. Native executables run in guest userspace on private
original-layout objects. They are separate builds of the saved LLVM bodies,
not invocations of the running native kernel's allocator.
There are five stock loads and zero BPF entry executions. The libbpf C API
loaders, BTF reader, guest transport, driver, emitted LLVM/BPF/native objects
and compiler command lines remain compressed in raw.

## Source shapes and the transformation

The caller walks zones through `highest_zoneidx`, skips unmanaged zones,
selects the free-page counter using `order` and `defrag_mode`, and sometimes
walks online CPUs to add signed-byte per-CPU differentials. For each managed
zone it calls the real watermark function. A true child result exits the
caller; false advances to the next zone. The child tests reserves and then
walks allocation orders and migration-type free lists. These are the four
source loop headers recorded in [phases.csv](phases.csv). Earlier
[source/caller analysis](../zone-order-call-boundary/analysis.md) identified
the child's signed induction value originating in an unconstrained unsigned
order as a stock proof problem; an ordinary caller's range does not establish
a premise for independently verified globals.

[shape.cpp](shape.cpp) uses `CloneFunctionInto` for the saved root and, for
combined variants, `InlineFunction` on its single actual watermark call.
LLVM SROA removes the compiler's temporary scalar argument array after
inlining. The transform demotes cross-block definitions and PHIs, repeats
spill selection for new PHI loads, and carries these full-width values in
the continuation. Each original backedge becomes a pending return;
dispatch resumes at the original header. All original comparisons, reads,
early exits and subsequent callee-result uses remain. No source attempt cap,
new order range, verifier change or bytecode editing is introduced.

The combined fixed cells in [arguments.csv](arguments.csv) are order,
highest zone, encoded first-zone address, phase and Boolean answer. Phase
0 captures inputs, 1/2 resume the caller's zone/CPU loops, 3/4 resume the
inlined child's order/migration loops, and 5 is sticky completion. Status
0 is pending, 1 completed, 2 invalid phase or NULL record; the answer cell
is valid only when completed. The known argument-cell address is derived
from the current checked record on every entry, while captured source
addresses retain their original values. Integer transport grants no new
kernel-pointer rights.

[state.csv](state.csv) records 49 u64 cells/392 bytes for caller-only cuts
and 59 cells/472 bytes for combined cuts, including 54 conservative spills.
These are measured generated layouts, not minimum liveness requirements.
Both generated steps have zero remaining loops, while the caller-only
module still calls the original two-loop child. Four/sixteen-call groups
are ordinary direct BPF functions that stop on completion; they are not
a compiled runtime or a scheduler. The load fixture calls a selected
step/group once and exposes its status through the old Boolean wrapper;
that wrapper is load-only and does not implement source completion.

## Five stock-verifier verdicts

[admission.csv](admission.csv) retains actual loader return codes and
terminal stock statistics:

| Variant | Loaded slots | Processed instructions | Total/peak states | Verdict |
|---|---:|---:|---:|---|
| Original caller and child | 445 | 143,376 | 1,560/1,560 | 8,193 jumps too complex |
| Caller-only cuts, original child | 565 | 324,061 | 3,897/3,897 | 8,193 jumps too complex |
| Combined one-step | 492 | 787 | 51/51 | admitted |
| Combined four-step group | 507 | 750 | 48/48 | admitted |
| Combined sixteen-step group | 555 | 798 | 54/54 | admitted |

Both rejected closures reach the jump-sequence limit before the logged
1,000,000-instruction limit. Compact level-4/64-KiB logs retain the terminal
failure but not the first source PC or named independent safety checks.
Therefore this experiment does not assign the original closure's first
failure to a particular source header. The caller-only control shows that
removing caller backedges is insufficient with the original child retained.
Actual child inlining plus four cuts removes that remaining cyclic burden
in the measured combined objects.

The combined objects use level 2/256-MiB diagnostic storage. Budgets and
verifier are unchanged; only log detail differs. [named-checks.csv](named-checks.csv)
contains independent successes for `pgdat_step`, all six real read helpers,
and each group. Loader globals are 8/9/9 including the entry; named
independent successes are 7/8/8. The logged argument-size warning remains
in [diagnostics.csv](diagnostics.csv); successful rc 0 with errno 22 is stale
errno, not a failure. [btf.csv](btf.csv) records actual function linkage.

[functions.csv](functions.csv) measures original caller 267 instruction
slots/80 stack bytes, child 156/24, and combined step 468/16. Caller-only
step is 378/16 plus the original child. The combined step has 66 static
memory-load and 84 memory-store sites; group callers add 15/63 slots and
zero stack. Six real read helpers each use two slots. Loaded-slot counts
are the loader's rewritten program totals; ELF function counts describe
unloaded object bodies. Record traffic sites, code size and processed proof
work do not establish executed spill counts or cycles. Different verification
contexts explain why grouped proof totals need not increase monotonically;
this experiment does not identify every pruning decision.

## Native execution, pending and Boolean results

[native-cases.csv](native-cases.csv) retains all 6,720 comparisons;
[native-summary.csv](native-summary.csv) summarizes 2,240 logical input
combinations for each group size. Inputs span ten private zone/counter
profiles, orders 0/1/2/5/10/11/31, highest zone -1/0/1/2, both defrag values,
and CPU masks 0/1/0x55/0xff. [profiles.csv](profiles.csv) records empty,
unmanaged, early/late-success and failure cases, positive/negative counters
and CPU differentials. [layout.csv](layout.csv) records the saved zone,
free-area and list-head layouts: 1,216/72/16 bytes. The selected counter
index 1 corresponds to `NR_FREE_PAGES_BLOCKS`, not a CMA counter.

The actual native saved root runs once per logical input. A separate
arithmetic predicate for these fixture profiles also runs once; each
transformed group runs to completion and compares its answer to both.
Observation hooks compare every original read's address, value and width
in order, including source global mask, offset and selector loads and
all six inherited read helpers. Generated record traffic is excluded.
All 6,720 answers and traces agree, including at most 102 source reads
per operation and 26,269 reads across the logical matrix. The extra
predicate is a fixture reference, not a second native Linux kernel oracle.

| Calls per group | Pending returns | Caller / child pending | Maximum group calls | Pending interpreted as false: wrong answers |
|---:|---:|---:|---:|---:|
| 1 | 4,172 | 2,931 / 1,241 | 24 | 408 |
| 4 | 609 | 317 / 292 | 6 | 166 |
| 16 | 20 | 17 / 3 | 2 | 3 |

Every one of the 4,801 pending returns copies the full record into a distinct
allocation while the old allocation is live. Address, result, read-trace
and canary checks have zero errors. Completion is stable without further
reads or state changes; invalid phase 99 and NULL records reject without
source reads in all cases. The 1,536 child-loop suspensions resume inside
the inlined source and eventually feed its original Boolean exit path.

The negative column classifies the observed first pending result as if a
caller immediately returned source false. That would give 577 wrong
answers over these comparisons. It is not an executed broken nested-call
implementation and does not measure separately resumable call frames.
It demonstrates why pending is a control status with a separate result,
even though both pending and a legitimate Boolean false contain zero.

## Failed attempts and limits of the result

[attempts.csv](attempts.csv) cites every attempt under the raw root;
[commands.csv](commands.csv) retains compiler command outcomes. Attempt 1
ends on the host: the phase parser expected plain debug names, but the
frozen source uses hex-encoded `__wk_btf_...` names for the child. Decoding
those names repairs reporting; no guest ran. Attempt 2 also ends before
KVM: caller-only cuts move the original fixed `[2 x i64]` argument array
to the dispatch block, so BPF code generation reports `unsupported dynamic
stack allocation`. Attempt 3 moves this originally static entry allocation
to the new first entry block and completes all three guests/five loads.
This does not authorize hoisting conditional or variable-size allocations.
Inlining/SROA removes this argument array in the combined variants;
remaining 16-byte stack use is the measured backend frame.

All attempted source versions and both failed work archives remain compressed.
The host extract rerun in `extract-review.log.gz` reproduces all 15 CSVs
byte-for-byte and checks that their cited raw paths exist; this is report
validation, not another guest execution.
After execution, the published fixture renames the counter-selector local
from `cma` to `blocks`; its expressions are unchanged. The runner's docstring
and unused import were also cleaned up. Raw retains the executed source.
No admission or equivalence claim comes from those cosmetic edits.

Private stable objects do not establish allocator-wide consistency,
concurrent counter/list changes, source-address lifetime or legal preemption
between steps. The historical lowered read interfaces are not a test of
U's current per-CPU or typed-store rule. Inlining one callee may expand
code and frames elsewhere; this one result does not justify whole-closure
inlining as a general strategy. A compiled runtime must still provide
legal same-context completion and typed object authority. No product rule,
WK gain, BPF execution, kernel change, whole-image batch or timing study
is credited. The 15 committed CSVs total 372,599 bytes; compressed raw is
retained after publication, with only byte-compared own scratch retired.
