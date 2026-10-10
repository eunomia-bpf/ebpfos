# More recurrence work obscured private-step argument ranking

The [work-count prototype](../../experiments/proto/bpf-private-continuation-work-count/README.md)
retained twenty stock-loaded programs, four groups of pointer-first/last steps
at sizes 4/16 plus empties, and one shared map. Identical target order, seeds
and 255-record forward walks ran with zero or 112 recurrence iterations per
record. Each of 31 trials ran both workloads, both group directions and both
window orders; workload/group precedence alternated together with trial parity.
Task hardware cycles included user/kernel; TSC ticks remained separate.

Ten of 32 BPF median argument-order signs changed between workloads, nine at
size 16. That does not establish a new winner: all sixteen heavy size-16
last-minus-first middle halves contained zero, versus one cheap comparison.
Across both sizes, 27/32 heavy middle halves contained zero, versus 11/32 cheap.
Six of 32 paired work-induced contrast changes excluded zero (five positive,
one negative), all size 16; medians spanned −612.2 to +997.6 cycles per invocation.
All 32 BPF group-direction contrast-change middle halves contained zero.
Small descriptive quartiles are not confidence intervals or a proof of no effect.

Native code also changed: 14/32 median signs flipped. Its sixteen work-induced
contrast changes whose middle halves excluded zero depended on window order:
eight size-4 forward-window changes were negative; eight size-16 reversed-window
changes positive. Added work cost median 99,059.7–100,395.8 BPF and
103,117.7–105,317.0 native adjusted cycles per invocation; every corresponding
middle half was positive. Each invocation added 28,560 recurrence iterations.
These measurements cover the whole path, including remaining entry/map/state
and controller costs, rather than an isolated JIT call or recurrence instruction.

Retaining code and data removes reload changes within this comparison, but
changing work changes executed paths and history. Precedence shares trial parity;
window rotations, warming, predecessors, placement and host scheduling remain.
A point-sign flip should not be promoted to a compiler argument-order rule.
The next useful control is longer warming on the same retained heavy-work code.

[Paired contrasts](../../experiments/proto/bpf-private-continuation-work-count/paired-cycles.csv),
[paired work changes](../../experiments/proto/bpf-private-continuation-work-count/paired-work-change.csv),
[work costs](../../experiments/proto/bpf-private-continuation-work-count/work-cycles.csv)
and [every timing window](../../experiments/proto/bpf-private-continuation-work-count/samples.csv)
retain the data. All twenty loads admitted, 8,192 native and 8,192 BPF initial
final-state checks matched, and all 7,936 timed final snapshots matched. This
establishes no Linux volatile history, fault, concurrency, field authority or
WK improvement.

Raw: `results/proto-bpf-private-continuation-work-count-20261010/`, covered by the
linked analysis and 28 adjacent CSVs totaling 964,668 bytes. One real KVM run;
no whole-image batch, product/kernel change or canonical artifact copy.
