# Sharing effectful groups helped cycles only where groups executed

Proof-work and text-size results need actual workload timing. Sharing a
larger effectful body reduced the per-step penalty on inputs that execute
whole groups, while remainder calls kept much of their overhead.

## What happened

The 2026-10-10
[prototype and analysis](../../experiments/proto/archive/loops/loop-volatile-cycles/README.md)
and its [24-row summary](../../experiments/proto/archive/loops/loop-volatile-cycles/results.csv),
[paired differences](../../experiments/proto/archive/loops/loop-volatile-cycles/paired.csv),
[2,424 samples](../../experiments/proto/archive/loops/loop-volatile-cycles/samples.csv) and
[admission extract](../../experiments/proto/archive/loops/loop-volatile-cycles/admission.csv)
record the same C source compiled at O2 by Clang/LLVM 18.1.3 for native
x86 and BPF v3. Unchanged stock Linux 7.1.8 #10 ran in one-vCPU/4-GiB KVM.
Raw: `results/proto-loop-volatile-cycles-1024-20261010/` and
`results/proto-loop-volatile-cycles-20261010/`.

The recurrence retains a volatile field write after every step, a bound of
127 and sixteen-step grouping. Inline, shared-step and shared-group styles
process identical volatile input tables, with step calls retained for group
remainders. The 1,024-input harness rotates six BPF/native entries across
101 rounds for zero, remainder-only, whole-group and mixed distributions.
All 2,424 timed batch sums and final fields match an independent oracle;
inputs remain unchanged. Task hardware cycles and TSC ticks are separate.

Whole-group BPF medians are 274.734/560.791/275.186 cycles/input for
inline/step/group; mixed medians 182.603/372.626/198.678. Paired step-minus-
group differences are 285.720 (middle half 285.103–286.396) and 173.877
(173.228–175.241), positive in all 101 pairs in each distribution. Whole-
group group-minus-inline spans zero in its middle half; mixed retains
15.745 cycles overhead (15.114–16.875). Remainder-only group is 1.497 cycles
slower than step despite the same source step-call count.

Shared-step text is smallest: 812 JIT bytes, versus 1,040 for group and
1,168 for inline. Entry batching dominates processed work: 98,812, 98,626
and 98,967. Source accounting for whole groups changes 79,872 step calls
to 4,992 group calls; mixed changes 50,048 step calls to 2,816 group plus
4,992 step calls. No dynamic call counter or per-store observer was added.

## Root cause

Sharing a sixteen-step body amortizes calls, address loads and machine
frames over more work. It does not amortize the unchanged remainder
helpers. Disassembly establishes retained JIT map loads and frame setup;
native code uses a mask table and optimizes the final odd step into a tail
jump. Different caller code, register allocation and code/data placement
remain. These measurements cannot isolate a universal cost per call or
identify the cause of the small remainder-only difference.

The initial 4,096-input benchmark itself failed the stock 8,193-pending-
jump limit at 73,727 processed instructions, before timing or further
loads. A distinct 1,024-input benchmark loaded. This changes source work
per batch; it is not admission evidence for the original benchmark or a
fix for Linux. The failed archive and zero-execution verdict are preserved.

## Options and trade-offs

Inlining avoids the step ABI and has larger text. Sharing each step saves
text but repeatedly pays ABI/address work. Sharing a whole group spends
text to reduce call frequency; its benefit depends on the count/remainder
distribution. Outlining remainder bodies could reduce that remaining
cost and needs a separate control. Real Linux effects, faults, observers
and contexts need faithful treatment, not dropped writes. These choices
fit [Design P2–P4/P6 and Measurement](../design.md).

## Decision and rule location

No product rule, WK admission gain or near-native kernel performance claim
follows. [Design](../design.md) owns faithful compilation and performance;
[AGENTS.md](../../AGENTS.md) owns unchanged verification and real evidence.
Every raw sample remains, including ten negative values after baseline
subtraction. No perf multiplexing was observed. Clocksource was unobserved;
the reported cycle counter is hardware perf, with TSC ticks separate.
Host scheduling/frequency and entry/counter glue are unresolved confounders.

## Notice it early

Measure distributions that isolate whole groups and remainders, preserve
paired samples and code, distinguish source accounting from dynamic
events, and inspect the benchmark's own verification costs. Keep native
optimizations visible rather than pricing two different call shapes as
the same instruction.

## Related lessons

The later [shared remainder control](px2-loop-volatile-remainder-cycles.md) changes helper placement with its own timing cohort. Source call counts, actual hardware cycles and proof costs remain separately measured; its no-remainder slowdown prevents assigning all timing to fewer helper calls.

[Group proof/text costs](px2-loop-volatile-group-outlining.md),
[performance attribution](performance-attribution.md),
[native tail calls](px2-native-tailcall-comparison.md),
[pending jumps before processed work](px2-paired-byte-counter.md),
[store events versus final values](store-event-versus-final-value.md).
