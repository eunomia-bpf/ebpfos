# Equal caller counts did not determine the cost of sharing

Equal caller counts, helper-call totals and JIT text do not determine runtime
cost. Changing when complete input records reach each caller can affect each
placement without establishing a consistent change in sharing's penalty.

## What happened

The 2026-10-10 [59ba9799](https://github.com/eunomia-bpf/ebpfos/commit/59ba9799)'s [prototype analysis](../../experiments/proto/archive/loops/loop-caller-order/analysis.md),
[timing summary](../../experiments/proto/archive/loops/loop-caller-order/results.csv),
[sharing pairs](../../experiments/proto/archive/loops/loop-caller-order/sharing.csv),
[order pairs](../../experiments/proto/archive/loops/loop-caller-order/order.csv),
[all samples](../../experiments/proto/archive/loops/loop-caller-order/samples.csv),
[complete input records](../../experiments/proto/archive/loops/loop-caller-order/config.csv),
[admission](../../experiments/proto/archive/loops/loop-caller-order/admission.csv) and
[loaded function sizes](../../experiments/proto/archive/loops/loop-caller-order/functions.csv)
record one-vCPU/4-GiB KVM on unchanged canonical Linux 7.1.8 #10, with stock
verifier/JIT. Clang/LLVM 18.1.3 compiled matching C at O2 for BPF v3/native
x86. Raw: `results/proto-loop-caller-order-20261010/`.

Both programs loaded once; each then processed two orders of the same 256
complete records. Eight distinct recurrences either inline eight updates or
call one common helper; every update writes a volatile field. Blocked order
visits sixteen consecutive records per caller; interleaved order visits all
eight callers in each round. All 3,232 timed BPF/native batches matched the
independent single-step oracle's sum and final field, with inputs unchanged.

JIT text stays 3,778 inline / 2,741 shared bytes. Source group-helper calls
stay 0/256/3,584/1,920 per batch for zero/small/groups/mixed tables in either
order. Yet zero-count BPF inline interleaving-minus-blocked cost is +4.926
cycles/record, middle half +2.082 to +7.707, 83/101 positive pairs, despite
no dynamic group-helper call. Identical code and work counts alone did not
make the observed timing identical.

Small-count BPF sharing penalties are +5.781 blocked and +5.793 interleaved,
with positive middle halves and 87/92 positive pairs. Mixed BPF penalties are
+7.613 blocked and +2.426 interleaved. Their within-trial order-driven change
is −6.621, middle half −29.660 to +4.016, 33/101 positive pairs. All eight
BPF/native changes in sharing penalty have middle halves containing zero.
The run does not establish a consistent improvement from interleaving.

## Root cause

Changing only the selector would associate a caller with different counts
and seeds. This experiment moves complete records, preserving each caller's
inputs and the work totals. Their temporal count/seed ordering also changes;
this does not isolate branch prediction, instruction caches or a call price.
Native dispatch uses jump tables; BPF dispatch uses branches. Native shared
recurrences preserve registers and make loop calls, while inline bodies are
leaves. Layout and register allocation also differ between placements.
Inference: a placement estimate based only on static text or counts misses
temporal input order and the generated path. The observed zero-count cost
cannot be explained by dynamic group calls, which do not execute there;
no individual CPU mechanism was isolated. [Order pairs and actual inputs](../../experiments/proto/archive/loops/loop-caller-order/order.csv),
[complete-record permutations](../../experiments/proto/archive/loops/loop-caller-order/config.csv).

Both orders use the same loaded programs and code addresses in one guest,
so order does not trigger a new verifier or JIT compilation. Processed
instructions remain 39,602 / 36,941, total states 2,410 / 2,413 and peak 232.
The timing question is separate from proof work and text size.

Eight variants rotate within each trial. One baseline per kind cancels
exactly in placement/order differences, but the timed windows are separate.
All 52 negative adjusted-cycle samples and all outliers are retained, with
no filtering, scaling or timed-variant multiplexing. For example, mixed /
interleaved / BPF inline trial 62 measured 73,410 cycles against a 251,573
baseline: −178,163 adjusted cycles, not negative work. TSC measurements
remain separate and have no negative adjustments. Scheduling, frequency and
host contention were uncontrolled. Quartiles describe this run; they are
not confidence intervals or a proof of no difference.

The order change in sharing is a four-window contrast computed per trial;
a difference of marginal medians would answer a different statistical
question. Aggregate matching does not establish every volatile store, fault
or concurrent observation. The permutation changes the workload's event
order and supplies no permission to reorder Linux source effects.

## Options and trade-offs

Measure representative temporal orders as well as counts when deciding
inlining or shared-body placement; fixed count distributions alone leave
performance uncertain. Predictable interleaving can change both placements
without establishing a changed sharing penalty. An unpredictable complete-
record shuffle is a further control, not an inference from these results.
No Linux-function speed, WK gain or general placement policy follows.
[Design P2–P4/P6/P9](../../docs/design.md) owns source semantics and placement;
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns stock verification and execution evidence.
This is measurement effort with no product or kernel change.

Inlining avoids group calls at repeated-text cost; sharing reduces text but
adds calls/register frames. Comparing full record permutations on the same
loaded programs costs measurement effort without recompilation or different
stock checking. It preserves per-caller inputs for this comparison, but the
workload's dynamic store order changes: applying that permutation as a Linux
compiler rewrite would need a separate semantic argument. Additional shuffled
or representative workloads could refine placement decisions; these results
do not price a call or prove branch/cache behavior. [Control construction and
scope](../../experiments/proto/archive/loops/loop-caller-order/analysis.md).

## Decision and rule location

Keep input order and the paired comparison explicit under [design
Performance/P2–P4/P6/P9](../design.md). No general placement policy or source
reordering rule is selected. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged stock
limits and real evidence; these toy loads supply no whole-image gain.

## Notice it early

Permute complete records, then check exact per-caller count/seed membership
and unchanged code addresses. Compute the four-window order effect within
each trial before summarizing; subtracting marginal medians answers another
question. Retain all samples and distinguish descriptive middle halves from
confidence intervals. Include zero-count controls when counts are used to
explain timing. [Executed recipe and extracted distributions](../../experiments/proto/archive/loops/loop-caller-order/analysis.md).

## Related lessons

[Previous sharing timings](px2-eight-caller-sharing-cycles.md),
[performance attribution](performance-attribution.md),
[store events versus final values](store-event-versus-final-value.md).
