# Four-visit groups retained bounds but exhausted verifier work

Power-of-two quotient/remainder operations retained useful count ranges in the
saved trace, but fewer source loop iterations did not improve stock admission.

## What happened

On 2026-10-10, [ad12f11b](https://github.com/eunomia-bpf/ebpfos/commit/ad12f11badf2eb21cec49d3de222a9aeb62f6f23)
published the six-entry comparison and its adjacent CSVs.
The [four-visit prototype](../experiments/proto/archive/loops/bpf-loop-four-visit-groups/README.md)
compares paired versus four-visit explicit-pointer walks at bounds 34/35/36.
Four-visit entries run up to three remainder visits first, then divide the captured
count by four for countdown groups. BPF and separate native builds retain
`-fno-strict-overflow`; Clang 18.1.3/LLVM 18 compiles BPF v3. One real KVM guest
runs unchanged stock Linux 7.1.8 #10 verifier, JIT and budgets.

Paired controls reproduce admission at 34/35 (948,671 processed instructions)
and rejection at 36. All four-visit entries reject at 1,000,001 processed
instructions against limit 1,000,000: BPF program is too large. Four-visit total
states are 29,177/29,177/29,088, peak 1,225/1,225/1,208, maximum per instruction
61/61/53, mark_read 0. This differs from the preceding triple's map-bound rejection.
All failure counters stop early; they do not measure complete verification cost.

All 1,136 admitted BPF and 3,456 separate native checks match an independent
oracle. Rejected four-visit BPF entries never execute, while native checks cover
all valid counts and remainder classes. No timing, re-entry cost or WK gain.
Raw: `results/proto-bpf-loop-four-visit-groups-20261010/`; linked report and adjacent
CSV retain key data, with compressed full compiler/guest output and stock logs.

## Root cause

The first observed rejection is the processed-work budget. [Saved code and states](../experiments/proto/archive/loops/bpf-loop-four-visit-groups/loop-code.csv)
show the four-visit guard retaining count 1–34/35/36. A loop-entry comparison on
that same 64-bit value refines it to 4–34/35/36 before shifting right by two.
The first logged quotient is 1–8/8/9, first decrement 0–7/7/8, continuation
1–7/7/8; the remainder mask gives 0–3. This avoids the triple's separate narrowed
count and division in these logged states. It does not prove every later path,
all memory accesses beyond rejection or a unique pruning mechanism.

Code grows from 153 to 338 BPF slots, 29 to 63 conditional branches, and 24 to
56 direct call sites. Seven eight-target dispatch sites cover three remainder
visits plus four grouped visits. Compiler frames grow from 16 to 32 bytes and
static stack loads/stores from 2/2 to 7/5. Fewer iterations coexist with more
code and more peak states; these measurements alone do not assign causality
among dispatch, spills, remainder branches and pruning.

## Options and trade-offs

Four-visit native code also grows from 657 to 1,407 bytes. No four-visit JIT
exists because admission fails. Moving remainder visits after full groups is
a next small source-order control; it must preserve visit/effect order and still
be measured against unchanged limits. Do not enlarge budgets or alter bytecode.

Retaining paired groups costs more iterations but keeps the measured 34/35
admissions and smaller code/frame. Four visits trade those iterations for
seven dispatch sites and remainder branches; useful first-path bounds do not
settle their total state cost. Remainder placement is a modest fixture change,
while a general Linux lowering needs a source argument and controls for all
effects and counts. Runtime speed remains unmeasured because all four-visit
BPF entries reject. Faithful source transformations and unchanged stock checks
fit [design Compilation/Verification/Measurement](../../docs/design.md).

## Decision and rule location

This remains a prototype fact. [Design](../../docs/design.md) owns faithful compilation
and the current verifier rules; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns real execution
evidence. [The triple lesson](px2-three-visit-countdown-lost-count-relations.md)
records the preceding count-relation gap. Neither successful native checks nor
useful scalar bounds establish stock admission or CPU performance.

## Notice it early

Compare emitted count values and trace ranges alongside static code, stack and
exact stopping cause. Separate complete admitted counters from budget-capped
rejections and rejected programs from BPF execution/JIT measurements.

## Related lessons

[Three-visit count relations](px2-three-visit-countdown-lost-count-relations.md),
[paired bound-36 work limit](px2-paired-loops-hit-work-limit-at-36.md),
[larger loop groups](px2-loop-wide-grouping.md).
