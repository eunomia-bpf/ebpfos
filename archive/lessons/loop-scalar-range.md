# Equivalent loop counts lost verifier index bounds

A transformation can preserve the number of source iterations while changing the abstract facts the stock verifier uses to bound memory accesses.

## What happened

On 2026-10-05 [6032268b](https://github.com/eunomia-bpf/ebpfos/commit/6032268b) and the [numeric iterator range record](../history/2026-10-10-p-planner-rounds.md#loop-iterator-range) identify a specific distinction: `bpf_iter_num_next` proved termination, but the integer read from its pointer had no scalar range. Reconstructing a source PHI from it made `reusable_anon_vma` fail a three-element stack-array access. Checking the zero-extended ordinal against ScalarEvolution's proven maximum before reconstruction restored index 0..2 without shortening source work. The matched 1,009-root dd9 replay stayed 761 compiled, moved 18→19 admitted and 16→17 clean running; the newly admitted root had fourteen compiled calls and zero fallback. Raw `results/p-iterator-range-20261005.tar.gz` retains all stock loads, both KVM guests, twelve thousand native comparisons and the discarded stale-address preparation attempt. This is a bounded native-route result, not current closure-complete credit.

The 2026-10-07 [exact-count idiom](../history/idioms/exact-loop-counts.md) records SHA pointer-end normalization and a backward-copy regression: replacing its scalar remaining-count test led to offset -1 rejection in `results/p-asm-copy-chain-20261007/bpf-verifier.log`. The [P iterator archive](../history/2026-10-10-p-planner-rounds.md) records `reusable_anon_vma` losing bounds when an iterator-loaded scalar rebuilt a source PHI. [U history](../history/2026-10-10-u-imports-rounds.md) separately records overbroad LCSSA cleanup.

An earlier 2026-10-03 failure in [29149e2b](https://github.com/eunomia-bpf/ebpfos/commit/29149e2b) and [the staged-output report](../history/runtime-before-end-state/composed-writeback.md) lost a checked scalar bound before calling unchanged `set_normalized_timespec64`: the first bounded entry reloaded the frame scalar rather than passing the checked SSA value. The unbounded trial had exhausted verifier logging. Passing the checked value repaired the recorded bounded entry; `results/r-output-copy-20261003/{bounded-reuse,eleven}/console.log` records real KVM admission and six compiled calls for that provider, with zero fallback in the final run. Its accepted interval was ±4,000,000,000; other inputs went native. This was a historical partial route, not full-domain compilation, and staging/fallback are retired.

Inference: a newly loaded value did not inherit the branch fact about the earlier value. Keeping the checked SSA operand preserves verifier-visible correspondence cheaply; globally inventing a bound would change valid Linux behavior. Today's compiler must preserve full-domain source work through checked scalar relations or faithful compiled continuations, and stock verification still decides acceptance. Short bounded tests cannot establish that all loop inputs compile or predict continuation cost.

On 2026-10-10 the C++ assembly probe obtained `[64,65537)` for argument 3 at the actual guarded `sha256_finup_2x` call. Ordinary lifting and a temporary caller-conditioned lift of `sha256_ni_finup2x` both failed at `pc.2042`: an eight-byte store into a 128-byte private frame retained offset range `[65,2147483769)`. A PHI transfer trial also failed unchanged. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md) cite `results/p-frame-context-20261010.tar.gz` (`frame-diagnostic.log`, matched-object JSON, scoped source, rejected overlays and commands). These are LLVM 18.1.3 host diagnostics, with no BPF load or execution. The SSA shares count PHIs between block processing and finalization paths; inference: the real entry range does not supply the needed count/phase relation at that access. Independent entries cannot inherit a particular caller's guard. The candidate was withheld, with no product change or admission gain; [private-frame validation](../../tools/componentizer/plan/asm_private_frames.h) still requires bounds and initialization before discarding unknown initial bytes.

On 2026-10-10 the string-port family then failed its own expected-pointer check at instruction 671: the bounded width's variable shift left the expected step without a verifier range. Selecting the same byte widths as constants 1/2/4 preserved the diagnostic's computed values and allowed checking source index advancement; it is not a general source-kernel scalar repair. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md) cite `results/p-string-ports-20261010.tar.gz`, `step-before/` and the final 1,024-case KVM differential.

## Root cause

The later [correlated-frame analysis/CSV](../../experiments/p-asm-files/BATCH.md)
cites `results/p-sparse-frame-20261010.tar.gz`. Direct SUB/CMP equality
predicates, inverse comparison predicates and sibling-PHI incoming equalities
prove the SHA-NI frame bound under its actual caller's `[64,65537)` interval.
Crossing a PHI discards later instruction facts before constraining the
selected incoming values: applying one iteration's facts to another would
be unsound. The unconstrained entry, overrun, changed-phase and stale-iteration
controls still refuse lifting. This admits one caller-qualified IR definition,
not the independent assembly entry. WK's scoped stages then reach the real
512-byte stack rejection; its C caller reaches unsupported stack arguments.
Eight literal-length contexts match 1,024 native/BPF KVM pairs and admit on
canonical stock Linux. The variable-length representative still rejects stack
pointer subtraction. A frame-bound proof is not a stock admission proof.

Inference: exact arithmetic equivalence did not preserve verifier-visible correlations between cursor, count and index. The actual verifier facts, not just loop trip count, determined admission.

## Options and trade-offs

Caller-qualified assembly variants preserve an actual caller's range and phase
facts without assigning them to an independent entry. Tracking iteration-correct
PHI correlations costs compiler analysis but can discharge a frame bound;
carrying facts from another iteration is unsound. This is distinct from finding
a loop count and still leaves stock stack/call restrictions. [Detailed frame
lesson and controls](assembly-frame-bounds-need-path-and-phi-correlations.md).

Normalizing every loop is simple but can regress existing scalar proofs. Restricting exact-count rewriting to address-derived exit tests preserves useful source scalar branches with analysis effort. Static exact counts preserve semantics; arbitrary caps do not. Resumable unbounded work requires a compiled continuation with unchanged effects and context. These choices fit P3/P4; compare stock outcomes and measure re-entry cost.

## Decision and rule location

[Exact-count idiom](../history/idioms/exact-loop-counts.md) states the supported subset; [implementation](../../docs/implementation.md) requires regression repair first.

## Notice it early

Compare bounds at every memory access before and after a loop rewrite. Test backward copies, early exits, modular counts and empty inputs.

## A diagnostic record selector was reloaded after its check, 2026-10-12

Attempt 02 of the [local-output relocation prototype](../experiments/proto/archive/loops/continuation-local-output-relocation/analysis.md)
checks a two-slot selector, then LLVM reloads it after stores to diagnostic
memory. The second load has no inherited scalar range; the first BPF object
rejects the observer's address arithmetic at 302 processed instructions under
limit 1,000,000. Keeping the checked SSA value repairs that observer. Attempt
03 reaches a separate integer-address/map-pointer subtraction rejection at
335, with no BPF entry in either attempt. The final diagnostic retains its
saved scalar input base and runs all 1,500 comparisons. This changes no source
parser access or verifier budget and grants no typed source-pointer lifetime.
Check the emitted operand of the access, rather than the spelling of an earlier
source guard. All failures remain in the prototype's compressed raw and CSVs.

## Retained CPU selection across a callback

The RT two-CPU drain test at `results/rt-entry-set-concurrent-20261013-03/`
passed the address of its checked CPU selector to `bpf_loop`. The helper call
made its stack slot potentially modified; the following stop-array access
reloaded an unbounded scalar and rejected at 38 processed instructions with
`R2 unbounded memory access`. No source entry executed. The callback has its
own range check, but that does not restore the caller's earlier scalar fact.

The repaired C entry gives the callback a separate scalar context copy and
retains the original selector for its actual CPU-local pointer and final stop
check. This copies diagnostic context only, not Linux owned state. KVM then
admits both variants and executes two simultaneously retained source pointers,
with 160 entries/320 original calls matching a separate native guest.
[Analysis and CSV](../archive/experiments/rt-component-runtime/entry-set-concurrent-analysis.md)
retain the rejection, source change and complete result. No verifier rule or
budget changes; keeping source values outside callback-exposed storage preserves
the checked relation without assuming a callback cannot write its context.

## Checked slot pointer across a mutating call, 2026-10-13

The first [bound-completion diagnostic](../archive/experiments/rt-component-runtime/bound-completion-analysis.md)
checks a request slot selector, completes the input and then reloads that
selector for execution release. The compiled manager rejects at 1,673 processed
instructions: `R2 unbounded memory access`, invalid `ebpfos_execution_change`
arguments. The native counterexample executes, but the compiled source entry
does not. Taking the checked slot pointer before the call preserves the actual
bounded address; the second attempt admits and executes in both guests.
No source mask, argument substitute or verifier change is added. The earlier
check alone cannot justify a different load after a call.

## Related lessons

[regressions before new rules](regressions-before-new-rules.md), [loop caps short io](loop-caps-short-io.md), [pointer roundtrip origin](pointer-roundtrip-origin.md), [caller and PHI frame bounds](assembly-frame-bounds-need-path-and-phi-correlations.md).

## Spilling a completed prefix lost its source bound, 2026-10-14

The [trackpoint ID prototype](../experiments/proto/archive/loops/trackpoint-id-verified-steps/analysis.md)
retains three loops whose source maxima ScalarEvolution proves as 10/7/7,
and cuts only an unbounded string-length scan. Its first KVM pair in
`results/proto-trackpoint-id-20261014-01/` matches all 162 native originals,
but the 136-byte step rejects `infinite loop detected at insn 53` after 74
processed instructions, unchanged limit 1,000,000. No BPF case executes.
The cut's broad dominance-based selection spills the earlier prefix loop's
countdown and reloads it through saved memory; the verifier loses its relation.

Dominating a resume header does not make a value live there. The corrected
prototype selects outside-loop definitions that dominate the header and have
uses reachable from it, treating PHI uses on their incoming edges. Earlier
prefix-only values stay in SSA. In `results/proto-trackpoint-id-20261014-02/`,
the same native cases and complete traces agree; one cut/eight words/64 bytes
retain all three bounded loops. Step/group independently admit at 4,392/4,455
processed instructions and 324 compiled comparisons preserve 88,426 source
reads, zero errors. This is a measured single-loop shape, not a general
compiler liveness proof or live typed-object admission. Keep induction outside
continuation storage when it is not live across the cut; use proper LLVM
liveness and preserve PHI-edge semantics when folding the shape into a rule.

The [RT BTF-name batch and CSV](../experiments/rt-live/type-name-batches-20261020/analysis.md) reaches another loss after checked address lowering: LLVM proves at most 510 source backedges, but the emitted pointer comparison reaches the unchanged 8,193-jump rejection after 50,616 processed instructions. Exact-loop lowering now retains a constant maximum for pointer loops with early exits as an additional integer counter; all original conditions and effects remain. The repaired object admits after 98,659 processed instructions and executes 6,288 actual published calls with matching BTF decisions before and after rollback. Unknown maxima remain unchanged; this adds no guessed work cap or verifier exception.
