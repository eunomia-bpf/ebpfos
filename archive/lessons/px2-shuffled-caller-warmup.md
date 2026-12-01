# Repeating a shuffled trace during warmup changed measured costs

A randomly generated caller order can become a replay workload when the same
trace is repeated during warmup. Comparing only call counts, final values or
loaded code sizes then misses a measured cost difference caused by changing
the immediate preceding orders. The control distinguishes that observation
from an unproved CPU explanation. [Full analysis](../../experiments/proto/archive/loops/loop-shuffled-callers/analysis.md).

## What happened

The 2026-10-10 [prototype analysis](../../experiments/proto/archive/loops/loop-shuffled-callers/analysis.md),
[timing summary](../../experiments/proto/archive/loops/loop-shuffled-callers/results.csv),
[sharing pairs](../../experiments/proto/archive/loops/loop-shuffled-callers/sharing.csv),
[order/history pairs](../../experiments/proto/archive/loops/loop-shuffled-callers/order.csv),
[base records](../../experiments/proto/archive/loops/loop-shuffled-callers/config.csv),
[admission](../../experiments/proto/archive/loops/loop-shuffled-callers/admission.csv) and
[function sizes](../../experiments/proto/archive/loops/loop-shuffled-callers/functions.csv)
record one-vCPU/4-GiB KVM on unchanged canonical Linux 7.1.8 #10, stock
verifier/JIT. Clang/LLVM 18.1.3 O2 compiled matching native x86/BPF v3 C.
Raw: `results/proto-loop-shuffled-callers-20261010/`.
Publication: [be35ac51](https://github.com/eunomia-bpf/ebpfos/commit/be35ac516a87dd4088abd07da1ceb0dd658f445c).

Eight distinct recurrences inline eight updates or call a common helper;
every update writes a volatile field. Two programs loaded once, then processed
four orders at fixed counts 0/15/112. All 4,848 timed BPF/native batches
matched independent single-step sums and final fields, with inputs unchanged.
Text stays 3,778 inline / 2,741 shared bytes; proof work stays 39,602 / 36,941
processed instructions, total states 2,410 / 2,413, peak 232.

Two shuffled modes time identical records per trial. One immediately replays
the timed permutation four times during warmup; the other warms with four
different permutations. There are 101 distinct timed shuffles per count.
Both restore the timed table outside timing. Zero-count fresh-minus-replayed
BPF costs are +34.027 inline (middle half +31.855 to +36.621; 101 positive
pairs) and +35.609 shared (+32.656 to +37.344; 98 positive). No source group
helper call executes at zero count. Native differences are +25.438 inline
(+23.730 to +26.738) and +20.258 shared (+19.094 to +21.324).

At 15 steps, fresh-minus-replayed BPF costs are +37.586/+39.195 inline/shared,
both with positive middle halves; native +21.508/+19.961 also do. At 112,
BPF +34.902/+15.129 remain positive through their middle halves; native
+2.008/+0.809 span zero. All fresh-minus-blocked/interleaved placement
comparisons have positive middle halves. Warmup history and shuffled order
changed measured costs while text and input counts stayed fixed.

BPF 112-step sharing penalties differ: replayed +24.309 (middle half +21.035
to +26.969), fresh +4.488 (+1.648 to +8.016). Their within-trial penalty
change is −20.297 (−24.664 to −12.699), 18/101 positive. Native zero's penalty
change is −4.977 (−6.438 to −2.820); other fresh/replayed penalty middle
halves include zero. A single histogram did not specify the relative cost
of these placements either.

## Root cause

A pseudorandom sequence used repeatedly is a replay workload, regardless of
how it was generated. The paired control changes immediate warmup history
while keeping each trial's timed sequence identical. The measured difference
is consistent with history-sensitive execution; this experiment does not
isolate branch prediction, caches or another particular CPU mechanism.
Native entries use jump tables, BPF entries use branches; shared native
recurrences preserve registers and make calls while inline bodies are leaves.
The same loaded addresses are used across histories, but preceding variants,
layout/register choices and table-copy/counter glue remain relevant.

Inference: a shuffled origin was used as a proxy for unpredictable execution
without accounting for the immediately repeated trace. The paired measurement
establishes a warmup-history effect in this run, not which hardware state
caused it. [Identical-record paired control](../../experiments/proto/archive/loops/loop-shuffled-callers/analysis.md).

“Fresh” does not mean predictor reset or globally unseen input. Earlier
variants may have run the same timed permutation; four different warmups
precede this variant's timed window. Sixteen variants rotate within a trial,
so the comparison does not establish hardware unpredictability. Full
permutations are retained, including all warmups. Complete records move
together, preserving caller/seed distributions, but temporal seed ordering
changes with callers. This gives no permission to reorder source effects.

One baseline per kind cancels exactly in paired differences; separate windows
remain noisy. All 41 negative adjusted-cycle samples, zero negative adjusted
TSC samples and every outlier remain; no filtering, scaling or timed-variant
multiplexing. Zero / blocked / BPF shared trial 60 measured 23,829 cycles
against baseline 410,523, giving −386,694, not negative work. Clocksource
was unobserved; host contention, frequency and scheduling were uncontrolled.
Quartiles are descriptions of this run, not confidence intervals. Final
aggregate matching does not prove all dynamic stores or concurrent behavior.

## Options and trade-offs

Record the warmup sequence as part of a performance workload, and compare
replayed and other preceding orders on the same timed records. Replaying a
shuffled sequence is a valid warmed-path control; it cannot alone represent
unpredictable call targets. More CPU counters or a native branch-tree control
would cost further measurement effort and help distinguish causes. No
universal call price, Linux-function speed, WK gain or placement policy follows.

Keeping only replayed warmups is inexpensive and useful for warmed paths,
but narrows the workload represented. Identical timed records after different
warmups add trials/data without changing either program or stock admission.
Resetting predictors/caches would test a different execution condition and
require further controls; compiling a native branch-tree variant could
separate dispatch shape from the observed native jump table, at additional
build/measurement effort. None authorizes reordering Linux's volatile stores.
Under [Design P4/P6](../../docs/design.md), semantic fidelity is a prerequisite to
choosing placement from measured costs; text savings alone are insufficient.
[Code shapes and observation limits](../../experiments/proto/archive/loops/loop-shuffled-callers/analysis.md).

## Decision and rule location

The prototype's saved permutations, matched pairs and unfiltered samples
retain the actual workload. No compiler placement rule was selected.
[Design P2–P4/P6/P9](../../docs/design.md) owns compiler semantics/performance;
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns stock verification and honest execution
scope. No product or kernel code changed; this is a separate warmup-history
trap, rather than a new compiler rule.

## Notice it early

Save the complete timed and warmup records and state how many immediate
replays precede timing. Compare identical timed sequences across histories,
including zero work: a difference there cannot be the price of a group helper
that never ran. Inspect paired distributions and native/JIT dispatch shape,
keeping common-baseline cancellation distinct from separate noisy windows.
These checks reflect the retained zero-count control, not a new CPU model.
[Pairs and permutations](../../experiments/proto/archive/loops/loop-shuffled-callers/analysis.md).

## Related lessons

[Predictable caller order](px2-caller-order-sharing.md),
[performance attribution](performance-attribution.md),
[store events versus final values](store-event-versus-final-value.md).
