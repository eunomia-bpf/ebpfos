# Small loops can exhaust stock verifier proof work

Static BPF instruction count is a poor estimate of verifier proof cost. Input-controlled loops can generate enough path and state exploration to exhaust the unchanged verifier budget even when the emitted body is very small.

## What happened

On 2026-10-10 [8fb4b341](https://github.com/eunomia-bpf/ebpfos/commit/8fb4b341) tested eight fixtures with LLVM 18.1.3/BPF v3 against canonical stock `2d3e88d9f` in KVM. Unconstrained-count, recurrence and sentinel walks (12, 10 and 15 instructions) rejected at 1,000,001 processed instructions. Fixed/clamped counts, right-shifts and bounded retries loaded. Shape fixtures were load-only; accepted cases had named global success, and rejected log tails omitted the named start messages. [The report](../../experiments/proto/archive/loops/loop-shapes/analysis.md) and `results/proto-loop-shapes-20261010/` retain the logs and state statistics.

A separate executed recurrence used resumable steps; its context and timing limits belong to [the execution-context lesson](../../docs/dev/lessons/execution-context.md). This workstream reran neither control and gives no source-function admission credit.

## Root cause

Input-dependent state evolution made verification expensive; bounding fixture iterations reduced explored work. This does not show that every source loop has a finite source-visible bound.

## Options and trade-offs

Small bodies reduce code size but need not reduce verifier paths. Source-proven bounds preserve Linux semantics and can reduce proof effort; imposing an arbitrary cap changes operations. Faithful resumable lowering requires continuation state and context, costs runtime/compiler work, and must pass stock checks for each step. Raising budgets or hiding structure violates the invariant. P3/P4/P9 require distinct proof-cost and execution measurements.

## Decision and rule location

[Design Execution and P3/P4](../../docs/design.md) own bounded resumable steps; [CONTRIBUTING.md](../../CONTRIBUTING.md) keeps verifier semantics and budgets unchanged. The fixtures diagnose shapes, not newly admitted Linux bodies.

## Notice it early

Inspect processed instructions, total states and actual terminal diagnostics, rather than judging verification cost from static instruction count.

## Related lessons

[loop scalar range](loop-scalar-range.md), [loop caps short io](loop-caps-short-io.md), [execution context](../../docs/dev/lessons/execution-context.md).

## Source arithmetic bound and repeated scalar slices, 2026-10-11

The [GCD prototype](../../experiments/proto/archive/loops/gcd-source-bound/analysis.md) selects
one saved WK scalar infinite-loop failure. In its efficient branch, both header
operands are positive odd values; subtracting the smaller and removing powers
of two makes the next mathematical sum at most half the old one. A conservative
65-visit unfolding follows from u64 width rather than a caller work cap. The
prototype manually establishes this premise; no automatic bound recognizer or
complete-source transformation is installed.

Stock KVM rejects complete source, the fast-only loop and outlining alone as
infinite at 393/390/200 processed instructions. Unfolding the fast branch admits
at 140,841 instructions, 15,052 total states and 3,127 peak states. Outlining
three integer shift-count slices before unfolding admits at 2,385 instructions
and 247 total/peak states. The root and all three helper globals have named
independent successes. Root-plus-helper slots fall from 4,545 to 974; each
helper has 60 slots and zero stack. These are proof costs and code sizes,
not cycles or a claim about every verifier pruning decision.

The corrected separate native LLVM comparisons cover 112,257 input pairs and
six results each, all matching std::gcd. That library reference also uses binary
GCD; it is not an independent division-algorithm control. The reference loop
observes at most 63 visits, whereas a deliberately four-visit unfolding gives
12,360 wrong results. The source arithmetic argument owns the bound; finite
coverage does not prove it. Raw `results/proto-gcd-source-bound-20261011/` and
fourteen adjacent CSVs retain successful/rejected checks, the earlier exit-value
bug and interrupted transfer separately. No BPF entry executes or WK gain is
credited; the frozen fast-branch premise excludes the complete source key's
mutable alternative. A finite bound plus reusable scalar proof boundaries can
help this source shape, while smaller functions alone leave its loop unresolved.

## Actual allocation loops become acyclic steps, 2026-10-11

The [compiled zone-watermark prototype](../experiments/proto/archive/loops/zone-compiled-steps/analysis.md),
raw `results/proto-zone-compiled-steps-20261011/`, cuts both actual source
backedges rather than imposing the earlier caller's 0–10 order premise.
Stock Linux 7.1.8 #10 rejects the saved original at 8,193 jumps after 323,447
processed instructions and 3,854 total states. Corrected separately verified
step/group functions admit at 342/357/405 instructions and 18/20/26 states.
The generated step has 229 instruction slots and zero stack bytes, versus
156/24 for the original, plus a conservative 272-byte continuation record.
These are admission and code/transport costs, not cycle measurements.

Two native KVM runs of the saved and transformed LLVM bodies match all
45,864 final answers, a separate allocation predicate and every read's
address/value/width. The main matrix re-enters from distinct record
allocations over 52,787 pending returns, at most thirty one-step calls.
Three further controls change all input cells after pending; captured-source
and correct steps return true while fresh-entry restart returns false.
The first native run already passed but three BPF cuts rejected after a
record-interior pointer became scalar on reload. Deriving that constant
address from the current checked record repairs the independently measured
admission defect; see [loaded pointer provenance](loaded-pointer-is-scalar.md).

The adjacent CSVs cite the original, failed cuts and corrected admissions.
Private counter/head shapes deliberately exercise fall-through and establish
no allocator-wide consistency, live-zone concurrency or kernel-context proof.
No BPF entry executes, product rule is installed or WK gain is credited.
This demonstrates one source-preserving work partition in tested inputs;
[Design Execution/P3/P4/P7](../../docs/design.md) still requires the actual compiled
runtime, source pointer lifetime/authority and legal same-context completion.

## Caller-only cuts leave the child's cycles, 2026-10-11

The [real caller/callee prototype](../experiments/proto/archive/native-abi/pgdat-inlined-steps/analysis.md)
extends allocation-loop cuts to saved `pgdat_balanced` and its actual
`__zone_watermark_ok` closure. Original and caller-only cuts both hit
8,193 jumps, at 143,376 and 324,061 processed instructions. Cutting the
caller's zone/CPU backedges leaves the synchronous child's two loops.
Compact logs do not identify the original closure's first source PC;
the measured conclusion is that caller-only cuts are insufficient.

LLVM-inlining the actual child, then cutting all four source backedges,
admits one-/four-/sixteen-step objects at 787/750/798 processed instructions
and 51/48/54 total states. Named independent checks pass for the combined
step, six real read helpers and group callers. Its conservative record is
472 bytes and its body 468 slots/16 stack bytes, versus original caller
267/80 plus child 156/24. The closure boundary, code cost and state cost
all matter; source-level function size alone does not predict proof work.

In native KVM, all 6,720 source/reference/transformed comparisons and exact
read sequences agree. There are 4,801 relocated pending returns, including
1,536 inside the inlined child's loops. Interpreting the first pending
return as immediate source false would produce 577 wrong answers; this
is classification of observed results, not an executed nested-call bug.
Pending must remain distinct from the source result while the original
callee-return path is preserved. Separately resumable callee frames and
the compiled runtime remain unimplemented here; broad inlining also has
code-size and frame costs. Raw `results/proto-pgdat-inlined-steps-20261011/`
and 15 adjacent CSVs retain two host failures, three KVM guests and all
five load verdicts. No BPF entry, current typed-pointer rule, WK gain or
general source-equivalence proof is claimed.

## Accumulated diagnostic membership paths, October14

The [RT filesystem lifecycle/CSV](../archive/experiments/rt-component-runtime/native-entry/lifecycle-analysis.md)
expands its preloaded worker TID list from8 to16. Accumulating all equality
results exhausts stock proof work at1,000,001 (16,333 total states, peak66),
before any filesystem entry attaches. Stopping at the first equal TID preserves
the fixture's membership predicate and admits its final source-containing
programs at390/408 processed instructions. Original Linux source and its field
tables are byte-identical to the preceding run; this repairs diagnostic
control flow, not a general source bound or WK admission gain. Both KVM
attempts and the initial mixed timing extract remain in the linked report.

## Bounded local iteration of a saved Linux walk, October 14

The [ACPI argument comparison/CSVs](../../experiments/proto/archive/loops/acpi-argument-verified-steps/README.md)
retains the source's next-link/index cut and its 176-byte record, then tests
an i32 SSA counter around the generated dispatch. Sixteen ordinary calls use
471 BPF slots/2,389 JIT bytes and671 verifier instructions; one bounded-16
loop uses417/2,171 and3,576 work. Budget64 keeps that code size but takes13,406
work. The1,000,000 limit and private-access helper instructions are unchanged.
The counter resets per invocation; source cursor/index values remain saved,
so the budget truncates no Linux operation. U's earlier prefix-object repair
is a control, not newly discovered admission.

Separate KVM matches5,064 original bodies and20,256 compiled comparisons,
including395,968 events, full final images and32,928 pending records. Raw
`results/proto-acpi-argument-steps-20261014-02/`, `-04/` and `-06/` separate the
native oracle, call controls and bounded forms; the analysis also retains
host construction/transport failures. Smaller emitted code does not imply
less proof work. No timing, live-pointer/runtime completion or WK gain is
claimed; choose local budgets using actual checker work and code size.
