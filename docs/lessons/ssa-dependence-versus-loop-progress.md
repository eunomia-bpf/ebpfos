# Depending on a loop counter did not prove progress

A machine-operation argument can depend on the loop counter while its result resets or stalls that counter. A syntactic dependency, an exact instruction descriptor and an exit comparison therefore do not establish an increasing recurrence or a finite iteration bound. This is a source-inspection finding in the [September 3 matcher](https://github.com/eunomia-bpf/ebpfos/commit/95c13e854f1dfbc614403c3ddd7f4c7a75cb936b), rather than a newly observed unsafe admission.

## What happened

On 2026-09-03 [95c13e85](https://github.com/eunomia-bpf/ebpfos/commit/95c13e854f1dfbc614403c3ddd7f4c7a75cb936b) added a C++ recognizer for an i64 PHI initially zero, an external i64(i64) machine-operation call, its result incremented by one and masked to 32 bits, and an unsigned upper-bound comparison on that normalized result. It required the actual backedge and `llvm.loop.mustprogress`. The recorded argument relation was `ssa-depends-on-loop-induction`: a depth-limited search through binary operations, PHIs and selects, accepting any path to the induction value. It did not prove a monotonic relation between the input, instruction result and prior counter. [Complete recognizer and dependency helper](https://github.com/eunomia-bpf/ebpfos/blob/95c13e854f1dfbc614403c3ddd7f4c7a75cb936b/tools/component-gen/ebpfos_pointer_provenance_pass.cpp).

The Python consumer narrowed that general source record to the exact `tzcnt $1,$0` template, direct i64(i64) ABI, constraints, symbol and descriptor identity. It matched the emitted result copy, 32-bit normalization, bound check, increment and backward register comparison, then replaced that backedge with a self-move. It recorded zero verifier backedge executions and a future obligation to restore native control flow. It did not inspect the pre-call input computation to prove that all bits below the current counter had been cleared. Thus the consumer's exact TZCNT check must be credited, while the missing input/progress argument remains distinct. [Complete consumer](https://github.com/eunomia-bpf/ebpfos/blob/95c13e854f1dfbc614403c3ddd7f4c7a75cb936b/tools/component-gen/target_upstream_jit_request.py).

The positive IR fixture forms `(-1 << counter) & mask` before the call, which is stronger than mere dependence. The byte fixture supplies that clearing pattern and checks the backedge substitution; negative controls refuse a BSF template and a wrong normalization mask. A reordered-block control checks instruction ordinals. These authored source/host controls supply no dedicated KVM log or comparison of complete Linux work in this patch. The fixture's particular input recurrence cannot be attributed to every recognized argument. [Whole controls](https://github.com/eunomia-bpf/ebpfos/blob/95c13e854f1dfbc614403c3ddd7f4c7a75cb936b/tests/target-upstream-jit-request/test_pointer_provenance.py).

## Root cause

The dependency search proves that an operand mentions the counter, not that the operation increases it. As an **unexecuted arithmetic counterexample** to that predicate, input `counter | 1` has the required binary-operation dependency, but TZCNT sees a set low bit and returns zero; incrementing gives one again while an upper bound of three is never crossed. This is an inference from the implemented predicate and the instruction semantics, not a claimed compiled control, a defined nonterminating LLVM execution under `mustprogress`, or a bad guest verdict. The annotation supplies no numeric iteration bound or complete repeated-state contract. [Predicate and recognized scope](https://github.com/eunomia-bpf/ebpfos/commit/95c13e854f1dfbc614403c3ddd7f4c7a75cb936b), [separate bit-count semantics](bit-count-backend-reformation.md), [progress-annotation problem](timed-loop-truncation.md).

## Options and trade-offs

Proving the actual bit-clearing relation, input width, zero case and terminal comparison costs compiler analysis but can justify the real source recurrence. Exact arithmetic lowering exposes that recurrence to the stock verifier at instruction cost; a single-instruction KOperation must preserve its actual result contract and supported machine interpretation. Neither choice makes descriptor equality alone a loop proof, and neither guarantees affordable stock analysis. The September source patches supply no measured runtime gain. [Actual matcher/consumer choices](https://github.com/eunomia-bpf/ebpfos/commit/95c13e854f1dfbc614403c3ddd7f4c7a75cb936b), [backend and zero-input trade-offs](bit-count-backend-reformation.md), [current Compilation/KOperations/Verification](../design.md).

Cutting the backedge reduces verifier work cheaply by removing repeated source effects; restoring it afterward changes the checked program. Adding a source-independent cap changes Linux completion. Faithful compiled steps must instead retain the counter, remaining work, resources and ordering and resume at legal boundaries, with compiler effort and re-entry cost to measure. Increasing budgets, private verifier analyses and Python bytecode projections are excluded by [AGENTS.md](../../AGENTS.md) and [design P2–P4/P7/P9 and Execution](../design.md). The separate [inner-countdown lesson](inner-countdown-versus-enclosing-cycle.md) concerns a valid local bound being reset by another cycle; this problem precedes that question because the local progress relation itself was not established.

## Decision and rule location

The historical matcher emitted its bounded-loop record and the packer cut the edge; that route is retired. Today's [design.md](../design.md) owns faithful C++ LLVM lowering, actual machine semantics and unchanged stock admission, and [AGENTS.md](../../AGENTS.md) prohibits hiding program structure from the verifier. General source-derived machine-operation progress and complete repeated-state admission remain **open**; this audit supplies no new execution or closure credit. [Historical decision](https://github.com/eunomia-bpf/ebpfos/commit/95c13e854f1dfbc614403c3ddd7f4c7a75cb936b).

## Notice it early

Inspect the actual operand recurrence rather than counting dependency edges. Compare the fixture's cleared-low-bit input with proposed stalling/resetting dependencies, zero input and the highest valid source index; inspect the final optimized CFG and retain every actual stock rejection. Check that normalization cannot invalidate the progress argument and that the admitted loop is the executed loop. These are proposed controls, not tests run by this audit. [Fixture and negative controls](https://github.com/eunomia-bpf/ebpfos/blob/95c13e854f1dfbc614403c3ddd7f4c7a75cb936b/tests/target-upstream-jit-request/test_pointer_provenance.py), [verified/executed divergence](verified-executed-program-divergence.md).

## Finite alignment wraps measured, 2026-10-13

The [aligned bitmap-area prototype/CSVs](../../experiments/proto/archive/loops/bitmap-area-verified-steps/analysis.md)
executes the original `bitmap_find_next_zero_area_off` in a separate KVM guest
and both returning forms against it. With 129 clear bits, start 64, request 1,
all-one alignment mask and offset 0, case 1138 returns aligned index 0. Offset 1
in case 1144 produces index UINT64_MAX and proposed end 0; the source returns
UINT64_MAX. These finite diagnostics retain unsigned arithmetic and match in
all forms. They are distinct from normal usable-alignment allocation requests.
`results/proto-bitmap-area-20261013-01/` retains execution and ordered reads;
1,152 original requests and 2,304 compiled comparisons pass at unchanged limits.
Depending on the previous index through rounding does not itself prove that
the aligned result advances. Caller contracts and non-wrapping relations need
their own evidence; these finite cases establish neither termination of every
unexecuted tuple nor a live allocation contract. The prototype retains each
source backedge as verified returning work and adds no completion cap.

The [October 20 RT query batch/CSV](../../experiments/rt-live/callable-query-batches-20261020/analysis.md) needs source-loop lowering after closure composition: once `strlen` is linked, the existing C++ selector sees the callee loop and represents `bpf_core_essential_name_len`'s proved finite outer scan with two numeric iterators. Keeping only the earlier per-unit preparation leaves a real 8,193-jump refusal. The source maximum, early returns and reads remain; no arbitrary cap or verifier budget changes. Fifteen compiler controls pass, and separate native/compiled KVM matches all seven files with 14 actual query calls. The neighboring declaration-tag query still exceeds the jump limit, and the array-copy query still lacks a public output-buffer extent; successful lowering of this scan supplies neither missing contract.

The [RT argument-index control](../../experiments/rt-live/btf-lookup-batches-20261020/analysis.md) also proves that post-composition source bounds do not guarantee stock admission: the argument scan has a 16-bit source maximum, but composing its modifier traversal produces an iterator-state loop refusal after 768 processed instructions. Retaining the source scan instead reaches 8,193 jumps after 196,699 instructions. Both refuse publication; existing UID bindings, native output, rollback and removal remain checked. Keep both lowerings and failures distinct from a verified callable component.

The [P whole-image follow-up/CSV](../../experiments/p-asm-files/composed-source-loops-20261020/analysis.md) puts this retry in the C++ compiled-unit linker. On 195 matched roots, seven limit stops advance to four admitted complete closures and three real callee loop refusals; the bloom hash remains over the instruction limit. Twenty compiler controls retain three unrelated bodies and prove recomposition idempotent, 1,026 host comparisons pass, and 257 original `parameq` KVM/native cases match. Whole-image complete closures rise 2,878→2,882 without losses; emitted iterator calls retain their source-body obligations. An earlier fixture's input-generation loop exceeded the instruction limit before reaching the function; its failed raw runs supply no execution credit.
