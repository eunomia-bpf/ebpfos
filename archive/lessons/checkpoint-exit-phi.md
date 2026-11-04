# An iterator exhaustion edge left loop exit PHIs incomplete

The October14 [iterator exit repair/CSV](../../experiments/u-imports/caller-loop-iterators-20261014/analysis.md)
recovers all eleven WK compilation losses in the shared finite-memory rule.
`SplitEdge` on a cached exit list also fails on parallel switch exits. Deduplicate
predecessor/destination pairs and split all edges from that predecessor together;
LLVM maintains PHIs and the iterator cleanup runs once. A switch counterexample,
33 source controls and six sequential-loop controls pass. These eleven outcomes
are host compilation recovery; their new KVM admissions remain pending.

The [switch-exit follow-up](../../experiments/p-asm-files/switch-loop-exits-20261023/analysis.md) extends the same dominating-exit rule to switch terminators. Preserve every source successor and exit PHI; use an original exit with values available at the latch for the source-proved exhaustion edge. Repeated switch edges still need one cleanup per predecessor/destination pair. The paired KVM relink gains three bodies and two complete closures; CPU-frequency execution matches 4,096 native inputs, while ACPI execution remains refused on the execution image at its existing typed-global stack-pointer store.

Adding a bounded iterator's exhaustion path changes the source control-flow graph. Every exit value must still have the correct incoming value on every predecessor, including cleanup blocks created by LLVM's loop transformations.

## What happened

The [2026-10-05 unified loop record](../history/toolchain-before-end-state/p-loop-native-entries/UNIFIED.md) reports that the first loop-enabled cohort compiled 776 roots: `folio_batch_move_lru` and `folios_put_refs` regressed to invalid LLVM modules. `SplitEdge` created LCSSA PHIs in iterator cleanup, and the added exhaustion edge had no incoming value. Supplying the original latch's last-iteration value restored both objects. The final combined comparison was 778 to 779 compiled; its sole new object came from the separate [DIV scratch fix](static-helper-scratch-allocation.md). No cohort admission or running gain was measured. Native LCSSA controls matched 4,000 inputs; a matching four-vCPU KVM fixture admitted parent/child at 87/72 processed instructions while the original million-iteration control rejected. Raw: `results/p-unified-loops-20261005/{11107-4.log,11113-4.log,iterators-lcssa-native.log,lcssa-kvm/console.log}`.

## Root cause

The [RTC formatting prototype/CSVs](../../experiments/proto/archive/loops/rtc-format-verified-steps/analysis.md)
retains a related PHI-edge repair in `results/proto-rtc-format-20261014-01/`.
Relocating private arrays creates constant-expression incoming pointers.
Materializing their computations immediately before each PHI produces
“PHI nodes not grouped at top of basic block”; no guest runs in that attempt.
The C++ repair materializes each incoming expression before its predecessor
terminator and leaves the original PHI value/edge intact. Final `-06/`
independently admits the 26-cut step and compares 1,944 separate-native KVM
cases with zero errors. This preserves SSA placement rather than inventing
an incoming value or weakening a verifier check.

The report identifies incomplete SSA maintenance after edge splitting. Inference: testing only loop-body outputs missed values used after cleanup and the extra predecessor introduced by the transformation.

## Options and trade-offs

Leaving the source loop unchanged avoids the defect but retains its stock proof-work failure. Completing PHIs with the source's last-iteration value requires CFG/SSA analysis and preserves the original exit result; inventing zero would make valid IR with wrong behavior. Bounded iterators add setup/cleanup work, whose cost must be measured. This is generic C++ compiler work fitting [Design P2/P3/P4](../../docs/design.md), with stock budgets unchanged.

## Decision and rule location

The loop transformation repaired the actual edges and reran the cohort. [Implementation lane rules](../history/2026-10-25-implementation-before-organization.md) require repairing regressions before new rules; [Design Execution](../../docs/design.md) requires faithful bounded work. The observed PHI bug was repaired; general kernel continuation remains open.

## Notice it early

Force LCSSA in controls and observe live values after the loop. Run LLVM verification immediately after each CFG mutation; include bypass, exhaustion and early-exit paths.

## Related lessons

[Checkpoint scalar snapshots](checkpoint-scalar-snapshots.md), [unselected-loop canonicalization](unselected-loop-canonicalization.md), [loop scalar range](loop-scalar-range.md).

## Unfolded bitmap exits, 2026-10-11

The [bitmap word-loop prototype](../../experiments/proto/archive/loops/bitmap-word-loop/analysis.md)
reencountered exit-value maintenance when unfolding a bounded real
`_find_next_bit` diagnostic. Its exit PHI can return the `nbits` parameter,
which is defined outside the cloned loop. The initial clone map described
loop instructions only; manually calling `MapValue` with
`RF_IgnoreMissingLocals` did not supply that unmapped local value. Adding
the resulting NULL to the exit PHI asserted before KVM (host rc -6).

The corrected C++ cloner identity-maps parameters and unchanged definitions
outside the loop before remapping carried and exit values. Module verification
and emission complete, and the bounded unfolded static control admits in the
one stock KVM run. The unchanged bounded root already admits; unfolding is
not an independent-global fix, and no source entry executes. Exit values
need mappings for both copied definitions and original external definitions;
validating only the loop body misses this case. Preserve the actual SSA
definition rather than inventing an exit value.
[Attempt extract](../../experiments/proto/archive/loops/bitmap-word-loop/attempts.csv), raw
`results/proto-bitmap-word-loop-20261011/5-unfold.log.gz` and `retry/`.

## LLVM-valid unfolding returned the first visit's value, 2026-10-11

The [binary-GCD control](../../experiments/proto/archive/loops/gcd-source-bound/analysis.md)
reencountered exit-value preservation in a different observable form. The first
cloner remapped existing exit PHIs but the equality exit directly used a loop
header value. That original definition dominated every unfolded path, so LLVM
verification passed. It still described the first visit, not the value from
whichever copied visit reached the exit. In a real native KVM run, 18,581 of
112,257 input pairs failed in each of the two unfolded forms. For (9,3), source
and oracle return three while the wrong unfolding returns nine. The other
source and outlined controls agree with the oracle.

Forming loop-closed SSA before cloning inserts PHIs for these escaping values.
Mapping each exit edge to its own visit then repairs the observed bug. The
corrected KVM run has zero differences over 673,542 native variant comparisons;
the two corrected source-bounded fast-branch unfoldings also admit in stock
KVM. No BPF execution or complete two-branch source admission is implied.
Raw `results/proto-gcd-source-bound-20261011/attempt-2/` retains the failing
executed objects, all inputs and outputs; adjacent failed-native and example
CSVs preserve the first wrong result. An SSA validity check alone cannot catch
selection of the wrong still-dominating source value. Observe results after
multiple visits and preserve every escaping definition, not just existing PHIs.

The [SHA inner-bound comparison/CSVs](../../experiments/proto/archive/loops/sha256-inner-source-bounds/analysis.md)
repeats this escaping-value error through LLVM's own `UnrollLoop` utility.
Without first forming loop-closed SSA, expanding eight eight-round visits
leaves the final chaining stores using the first group's values. The module
is LLVM-valid and the BPF program admits, yet all forty cases fail, with
560 trace/image error counts. A separate native expanded clone reproduces
exactly the same histories; the first wrong event is chaining store 329,
whose value equals the independently calculated eight-round sum. Raw
`results/proto-sha256-inner-bounds-20261014-01/` and `-02/` retain both
executions and the initial verbose-log overflow.

Forming loop-closed SSA only for the selected inner loop and preserving it
during expansion repairs those exit values. All forty corrected expanded
native controls agree with the original. The now-correct full expansion
exceeds the unchanged BPF backend stack limit; the smaller, incorrect live
set had concealed that cost. Expanding only input loading and schedule
construction leaves two cuts: eighty compiled comparisons agree, with a
584-byte scalar record plus 256-byte schedule and all 1,880 new-form saved
records independently checked. Raw `-03/` is build-only; `-04/` retains the
final separate guests. This repairs a compiler construction, not the checker
or backend. SSA validity and admission still require an independent source
comparison; canonicalize selected loops without disturbing unrelated ones.

The October14 [UTF character bounds prototype/CSV](../../experiments/proto/archive/loops/utf16-character-source-bounds/analysis.md) also exposes predecessor placement in its saved-state report. Its first model assigns ASCII exit-PHI cells only on the ASCII edge; case81 instead observes their stores before the predecessor branches to multibyte conversion (words39–41, after three retained events). The compiler and both separate KVM pairs already match native. Modeling all predecessor PHI stores, including conservative cells for an exit not taken, repairs the report without a compiler or guest change. All128 captured words at32,012 pending returns then match. Raw `results/proto-utf16-character-20261014-02/report-note.json.gz` records this report-only mismatch. Exact continuation audits must distinguish source effects from the private spill stores introduced by demotion.

## Nested-header resumption needs the outer PHI's loaded value, 2026-10-11

The [compiled strcspn step](../../experiments/proto/archive/loops/strcspn-compiled-steps/analysis.md)
cuts both nested scan backedges in the saved LLVM body. Demoting cross-block
instructions and PHIs initially produced a 160-byte frame. LLVM rejected the
new inner-header resume edge: loads inserted when demoting outer PHIs no
longer dominated inner comparisons, pointer arithmetic and completion uses.
Those loads were new definitions created after the original spill selection.

A second cross-block spill pass preserves them before either pending return.
The resulting 184-byte record passes LLVM verification; stock KVM admits the
step and four-/sixteen-call groups at 184/199/247 processed instructions. The
final native KVM run completes 6,348 comparisons with identical source read
sequences, six controlled mutations and 279,483 resumed calls from distinct
allocations, with no differences. No BPF execution or complete WK admission
is implied. Raw `results/proto-strcspn-compiled-steps-20261011/attempt-1/`
retains the failed compiler check; attempts 3 and 5 retain stock admission
and final native execution, with adjacent attempt, admission and summary CSVs.

The boundary must carry every value used after resumption, including values
introduced by earlier SSA repairs. Demoting the original PHIs alone is not
a complete boundary-state calculation. This is the same escaping-definition
obligation as exit cloning, now exposed by entry at a nested header.

The [continuation storage-sharing prototype/CSVs](../../experiments/proto/archive/loops/continuation-slot-sharing/analysis.md)
repeats value preservation at the storage level. Its phase-only negative
control passes LLVM verification and stock admission with an 80-byte record,
yet three of four separate-native KVM comparisons return wrong pointers and
all four read traces differ. One shared address is written with the current
input pointer before the old input byte's last load. Two other pairs lose
captures needed on later outer entries. The controls exercise those conflicts
together, not as isolated causal variants. No read faults or input writes occur.

Including return-to-resume edges in cell liveness and every store versus
still-live cells gives six colors and a 96-byte record. All 7,844 correct
layout/group comparisons preserve source pointers and ordered reads; stock
limits remain unchanged. Raw `results/proto-continuation-slot-sharing-20261012-01/`
retains both admitted controls and the safe layout. This finite fixture
establishes no typed pointer or compiled-runtime transport. Valid SSA and
bounded memory alone do not preserve a value whose storage is overwritten.
