# Smaller shared loop groups saved text without a consistent BPF timing gain

Reducing a shared loop body's width changes both helper text and each caller's inline remainder. A smaller admitted closure can require more calls and still have no consistent BPF timing advantage; source call counts alone do not select a faithful, fast compiler placement.

## What happened

The 2026-10-10 [7c73e44e](https://github.com/eunomia-bpf/ebpfos/commit/7c73e44e) [prototype and analysis](../../experiments/proto/archive/loops/loop-shared-group-width/analysis.md),
[summary](../../experiments/proto/archive/loops/loop-shared-group-width/results.csv),
[paired differences](../../experiments/proto/archive/loops/loop-shared-group-width/paired.csv),
[all samples](../../experiments/proto/archive/loops/loop-shared-group-width/samples.csv),
[admission](../../experiments/proto/archive/loops/loop-shared-group-width/admission.csv) and
[function sizes](../../experiments/proto/archive/loops/loop-shared-group-width/functions.csv)
record one small one-vCPU/4-GiB KVM run on unchanged stock Linux 7.1.8 #10.
Clang/LLVM 18.1.3 compiled matching effectful C at O2 for native x86/BPF v3.
Raw: `results/proto-loop-shared-group-width-20261010/`.

Three bound-127 recurrences write a volatile field after every update:
fully inline sixteen-step groups; a shared eight-step body with inline
4/2/1 tails; a shared sixteen-step body with inline 8/4/2/1 tails. All
three loaded. All 2,424 timed batch sums and final fields matched the
independent single-step oracle with unchanged inputs.

Eight-step shared text is 863 bytes against 1,209 for sixteen-step:
346 bytes smaller (28.6%). The recurrence shrinks 458 to 272 and helper
355 to 195; entry remains 396. Translated slots fall 202 to 149. Eight-step
also beats fully inline's 1,168 bytes. These are reported JIT function
bytes, excluding allocation padding and metadata.

Yet mixed-input paired BPF eight-minus-sixteen is −0.345 cycles/input,
middle half −3.141 to +0.937, with 43/101 positive pairs. Small counts
also span zero (−0.380; −0.919 to +0.219). Neither supplies a consistent
BPF timing benefit. Groups give −2.131 (−3.229 to −0.022), with all
outliers retained. Native eight-step costs +1.722 on mixed inputs
(+0.878 to +3.677; 89 positive pairs), and +1.022 on small inputs
(+0.756 to +1.282; 91 positive).

Mixed source helper calls increase 2,816 to 5,888 per 1,024-input batch;
whole groups 4,992 to 9,984. Small counts introduce 512 eight-step calls
where sixteen-step skips its helper. Source accounting is not dynamic call
measurement. Both zero-count BPF variants skip every helper but still
differ by −4.287 paired cycles/input; counts alone cannot attribute timing.

## Root cause

An eight-step group removes eight static updates from both the helper and
the maximum inline remainder. Actual JIT retains seven/eight static field
stores in recurrence/body instead of fifteen/sixteen. Its countdown admits
up to 15 iterations instead of seven. Both shared widths have three
functions, direct loop calls and machine frames. Native shared recurrences
also retain callee-save frames; native uses a caller mask table where BPF
uses branches. More calls do not determine the entire generated path.

Eight/sixteen processed instructions are 98,633/98,651, with equal 5,506
total and 379 peak states. The processed limit remains 1,000,000. Entry
batching dominates; these are toy proof counts, not Linux admission gains.
All eight ELF functions emit zero BPF stack sizes; machine frames remain.

Layout, register allocation, branching, entry/counter glue, host scheduling
and frequency can affect cycles. Native group-count middle halves are
particularly broad. All samples and extremes remain, with no filtering or
perf scaling. No timed variant reported negative adjusted values or
multiplexing. Hardware cycles and TSC ticks remain separate; guest
clocksource was unobserved.

## Options and trade-offs

Compiler placement must count both the shared body and each caller's tails.
Smaller groups can save text but add loop calls, and more callers can change
the balance again. Inline code avoids those calls while repeating bodies.
Measured distributions and both target compilers are needed before choosing
width; a source-call formula is insufficient. This is a compiler-placement
question under [Design P2–P4/P6](../../docs/design.md), with no product policy chosen.

Eight-step sharing combines a smaller body and smaller maximum inline tail, but doubles group-call opportunities and expands the loop from at most seven to fifteen iterations. Sixteen-step sharing has fewer calls at higher text cost; complete inlining avoids helper calls with repeated source updates. All retain the tested volatile-store source order, while aggregate output matching does not prove every dynamic event or fault. Compiler placement analysis takes more effort than choosing the smallest measured body; its cost must include caller tails, actual generated branches/frames and target-specific timing. The stock budget is unchanged and all three toy entries admit, so the 18-instruction proof-work difference between shared widths is not a Linux/WK gain. The [primary analysis](../../experiments/proto/archive/loops/loop-shared-group-width/analysis.md) leaves universal width and whole-kernel performance undecided.

## Decision and rule location

The [prototype and extracts](../../experiments/proto/archive/loops/loop-shared-group-width/analysis.md) own the bounded placement comparison. [Design Compilation and Performance](../../docs/design.md) own faithful automatic lowering and measured native comparisons.
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged stock admission and real evidence.
No whole-kernel speed or WK gain follows. Aggregate checks do not prove every
input, dynamic store event, fault or concurrent observation.

## Notice it early

Count helper and remainder text together, inspect actual static stores and machine frames, and compare paired distributions for zero, small, group-only and mixed counts. Zero counts skip both helpers yet retain a measured timing difference: do not attribute every cycle to source call frequency. Report native and BPF targets separately, preserving all outliers and unknown scheduling/frequency effects. The [paired/sample CSVs](../../experiments/proto/archive/loops/loop-shared-group-width/analysis.md) retain the inconclusive mixed BPF range and native cost; no filtered median or unobserved clocksource fills those gaps.

## Related lessons

[Inline remainders](px2-loop-volatile-inline-remainders.md),
[reuse among callers](px2-loop-shared-body-reuse.md),
[entry/helper copies](px2-entry-helper-text-sharing.md),
[performance attribution](performance-attribution.md),
[store events versus final values](store-event-versus-final-value.md).
