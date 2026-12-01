# Sharing effectful groups helped cycles only where groups executed

Proof-work and text-size results need actual workload timing. Sharing a
larger effectful body reduced the per-step penalty on inputs that execute
whole groups, while remainder calls kept much of their overhead.

## What happened

The 2026-10-10
[prototype and analysis](../../experiments/proto/archive/loops/loop-volatile-cycles/analysis.md)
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
fit [Design P2–P4/P6 and Measurement](../../docs/design.md).

## Decision and rule location

No product rule, WK admission gain or near-native kernel performance claim
follows. [Design](../../docs/design.md) owns faithful compilation and performance;
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged verification and real evidence.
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

The later [shared remainder control](px2-loop-volatile-cycles.md#px2-loop-volatile-remainder-cycles) changes helper placement with its own timing cohort. Source call counts, actual hardware cycles and proof costs remain separately measured; its no-remainder slowdown prevents assigning all timing to fewer helper calls.

[Group proof/text costs](px2-loop-volatile-outlining.md#px2-loop-volatile-group-outlining),
[performance attribution](performance-attribution.md),
[native tail calls](px2-native-tailcall-comparison.md),
[pending jumps before processed work](px2-paired-byte-counter.md),
[store events versus final values](store-event-versus-final-value.md).

<a id="px2-loop-volatile-remainder-cycles"></a>

<a id="px2-loop-volatile-remainder-cycles-sharing-remainders-saved-measured-cycles-while-adding-text"></a>

# Sharing remainders saved measured cycles while adding text

Smaller shared effectful bodies can reduce the remainder penalty, but
source call counts alone do not predict the resulting machine performance.

<a id="px2-loop-volatile-remainder-cycles-what-happened"></a>

## What happened

The 2026-10-10 [prototype and analysis](../../experiments/proto/archive/loops/loop-volatile-remainder-cycles/analysis.md),
[summary](../../experiments/proto/archive/loops/loop-volatile-remainder-cycles/results.csv),
[paired differences](../../experiments/proto/archive/loops/loop-volatile-remainder-cycles/paired.csv),
[all samples](../../experiments/proto/archive/loops/loop-volatile-remainder-cycles/samples.csv),
[admission](../../experiments/proto/archive/loops/loop-volatile-remainder-cycles/admission.csv)
and [function sizes](../../experiments/proto/archive/loops/loop-volatile-remainder-cycles/functions.csv)
record unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM, with the same
C source built native/BPF v3 at O2 by Clang/LLVM 18.1.3. Raw:
`results/proto-loop-volatile-remainder-cycles-20261010/`.

A bound-127 recurrence writes a volatile field after every update. The
previous sixteen-step helper retains per-step calls for the remainder;
this control also shares eight-, four- and two-step bodies. Inline code
is the third control. All three loaded. All 2,424 timed batch sums and
final fields matched the independent oracle with unchanged inputs.

Paired group-minus-new BPF savings are 9.986 hardware cycles/input on
mixed inputs (middle half 9.142–11.108; 92/101 positive) and 32.834 on
remainder-only inputs (32.091–33.513; 97/101 positive). Mixed still costs
5.578 above inline. Source helper calls per mixed 1,024-input batch fall
from 7,808 to 4,416; remainder-only calls fall from 9,984 to 3,200.

JIT text grows 1,040 to 1,337 bytes. The recurrence saves 88 bytes, while
three new helpers add 385. Translated slots grow 186 to 218. Processed
instructions rise only 98,626 to 98,666, with total/peak states unchanged
at 5,510/379; the entry loop dominates. All emitted BPF stack sizes are
zero, while actual JIT helpers still set up and tear down machine frames.

Whole-group inputs make the same 4,992 helper calls and never call any of
the new remainder helpers, yet the new BPF placement is 3.101 cycles/input
slower (middle half 1.919–4.207; 82/101 pairs slower). Native's corresponding
middle half spans zero. That result prevents treating fewer source calls
as a complete timing model.

<a id="px2-loop-volatile-remainder-cycles-root-cause"></a>

## Root cause

Disassembly shows retained volatile stores, one map-address load per shared
body, and ordinary JIT calls/returns. Sharing more updates amortizes those
calls and loads. It also adds text and changes branch/code placement. Native
keeps a table-based caller and final odd-step tail jump, while BPF keeps a
branch tree and calls/returns. The precise cause of the whole-group penalty
was not isolated; code/data addresses, register allocation, entry/counter
glue, host scheduling and frequency remain confounders.

<a id="px2-loop-volatile-remainder-cycles-options-and-trade-offs"></a>

## Options and trade-offs

Inlining avoids helper ABI work; sharing more bodies trades text for fewer
calls. Which wins depends on the input distribution and actual generated
code. This control does not establish a compiler policy, WK admission gain,
universal call price or whole-kernel speed. Aggregate matching values do
not prove individual store events, faults or concurrent observers.

Preserving each source volatile update keeps the tested final-value contract but does not prove every intermediate observation. Dropping updates for arithmetic folding would change that contract. All three forms still need unchanged stock admission; division of source work into helpers affects proof work and machine frames independently. The options fit [Design P2–P4/P6](../../docs/design.md), with no measured compiler-policy or whole-image benefit.

<a id="px2-loop-volatile-remainder-cycles-decision-and-rule-location"></a>

## Decision and rule location

[Design](../../docs/design.md) owns faithful compilation and native comparison;
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged verification and real evidence.
No new rule or product change follows. All samples, including eight negative
baseline-adjusted cycle samples, remain. No perf multiplexing was observed;
hardware cycles and TSC ticks remain separate. Clocksource was unobserved.

<a id="px2-loop-volatile-remainder-cycles-notice-it-early"></a>

## Notice it early

Keep controls that execute zero remainders as well as remainder-heavy and
mixed inputs. Report full function text, paired distributions, actual call
shape and stock admission separately from source event accounting.

<a id="px2-loop-volatile-remainder-cycles-related-lessons"></a>

## Related lessons

[Sixteen-step timing](px2-loop-volatile-cycles.md),
[performance attribution](performance-attribution.md),
[native tail calls](px2-native-tailcall-comparison.md),
[store events versus final values](store-event-versus-final-value.md).
