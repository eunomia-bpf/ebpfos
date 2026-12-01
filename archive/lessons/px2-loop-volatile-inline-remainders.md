# Inline remainders improved BPF timing and text versus separate helpers

Sharing the large loop body while inlining the remainder offered a different
text/timing trade-off. It still used more text than a fully inline recurrence,
and fewer source calls did not establish the same gain in native code.

## What happened

Evidence owner: the 2026-10-10 [d93ffed8](https://github.com/eunomia-bpf/ebpfos/commit/d93ffed8) control below. This lesson reads the published result, with no new guest execution.

The 2026-10-10 [prototype and analysis](../../experiments/proto/archive/loops/loop-volatile-inline-remainders/analysis.md),
[summary](../../experiments/proto/archive/loops/loop-volatile-inline-remainders/results.csv),
[paired differences](../../experiments/proto/archive/loops/loop-volatile-inline-remainders/paired.csv),
[all samples](../../experiments/proto/archive/loops/loop-volatile-inline-remainders/samples.csv),
[admission](../../experiments/proto/archive/loops/loop-volatile-inline-remainders/admission.csv)
and [function sizes](../../experiments/proto/archive/loops/loop-volatile-inline-remainders/functions.csv)
record one-vCPU/4-GiB KVM on unchanged stock Linux 7.1.8 #10. Clang/LLVM
18.1.3 compiled the same effectful C recurrence at O2 for native x86/BPF v3.
Raw: `results/proto-loop-volatile-inline-remainders-20261010/`.

The bound-127 recurrence writes a volatile field after every step. Fully
inline code and shared 16/8/4/2/1 bodies control a third placement: shared
sixteen-step body, inline remainder. All three loaded. All 2,424 timed batch
sums and final fields matched the independent oracle with unchanged inputs.

Paired BPF separate-helpers-minus-inline-remainder savings are 5.158 hardware
cycles/input on mixed counts (middle half 4.362–6.031; 94/101 positive) and
11.108 on remainder-only counts (10.837–11.402; 98/101 positive). The new
placement still costs 1.312 above fully inline code on mixed counts
(0.585–1.984; 87/101 positive). Whole-group middle halves span zero.

JIT text falls 1,337 to 1,209 bytes: the recurrence adds 312 bytes while
four removed helpers save 440. Function count falls seven to three, and
translated slots fall 218 to 202. Fully inline remains smaller at 1,168
bytes and 197 slots. All emitted BPF stack sizes are zero; machine frames
remain. Processed work is 98,651 versus 98,666 for separate helpers; total
states fall 5,510 to 5,506 and peak stays 379. Entry batching dominates;
these are benchmark proof counts, not Linux admission gains.

Mixed source helper calls per 1,024-input batch fall 4,416 to 2,816;
remainder-only calls fall 3,200 to zero. Yet native mixed paired savings
are −0.369 (−1.303 to +0.232), with only 34/101 positive pairs: no consistent
native gain established. Native remainder-only savings are 0.414, while
still costing 3.720 above fully inline code. Different compiler targets do
not necessarily benefit equally from the same source placement.

## Root cause

Actual JIT disassembly retains fifteen static remainder stores in the
recurrence and sixteen in the helper. Inlining removes remainder calls and
helper frames while keeping map-address loads in each selected body.
Sharing the main body retains its ABI/frame overhead; one caller does not
save text here after the caller and helper are counted together.

Native separate helpers tail-jump for the final odd step; the new code
inlines it but keeps its main helper-call frame. Native also uses a caller
mask table while BPF uses a branch tree. Code/data placement, register
allocation, counter/entry glue, host scheduling and frequency remain
confounders. No universal call price or precise attribution of the native
difference follows. More callers sharing a body might change the text
trade-off; that needs its own control.

## Options and trade-offs

Fully inline code removes helper calls but repeats the main body when more callers use it. Separate remainder helpers shrink individual call sites and add text/frames; inlining those tails retains their effects while eliminating those calls. A shared main body with inline tails improves the measured BPF cohort but supplies no consistent native mixed-input gain. More callers can amortize helper text and need a separate control. All variants must preserve volatile source updates, faults and observers and pass unchanged stock checks; final-value matching proves only tested outputs. The choices fit [Design P2–P4/P6](../../docs/design.md), at compiler-placement and measurement effort with no general product policy selected.

## Decision and rule location

[Design](../../docs/design.md) owns faithful compilation and native comparison;
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged verification and real evidence.
No product rule, WK gain or whole-kernel performance claim follows. All
samples remain, with no filtering, perf scaling or multiplexing observed.
Hardware cycles and TSC ticks stay separate; clocksource was unobserved.
Aggregate values do not prove every input, dynamic store event, fault or
concurrent observation.

## Notice it early

Count the entire caller/helper text and inspect both target compilers.
Measure distributions that exercise and skip remainders, preserve paired
samples, and report source accounting separately from measured events.

## Related lessons

[Shared remainder bodies](px2-loop-volatile-cycles.md#px2-loop-volatile-remainder-cycles),
[performance attribution](performance-attribution.md),
[native tail calls](px2-native-tailcall-comparison.md),
[store events versus final values](store-event-versus-final-value.md).
