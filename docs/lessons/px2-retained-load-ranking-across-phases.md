# Retained BPF loads can preserve rankings across timing phases

The [two-phase prototype](../../experiments/proto/bpf-private-continuation-timing-phases/README.md)
kept forty stock-loaded programs and one data map alive through two sweeps of
31 trials, using pointer-first/last private continuation steps at sizes 4/16.
Each sweep rotated eight groups and both window orders. Hardware task cycles
included user/kernel, with empty controls and separate TSC ticks.

All 32 BPF group/order/size median last-minus-first signs persisted between
phases, while groups continued to disagree about argument order. Three of
64 phase/group/order/size middle halves contained zero. Phase changes in the
argument contrast contained zero in 31/32 middle halves; the exception was
group 7 reversed size 4, +20.7 [6.8, 40.5] cycles per 255-record invocation,
without a sign flip. All 64 per-form BPF phase-change middle halves contained
zero. These quartiles describe these samples; they are not confidence
intervals or evidence of universal stability.

Fixed native code/data did not show the same median-sign stability: seven of
32 argument comparisons flipped between phases; three contrast-change and
two per-form phase-change middle halves excluded zero. Native group labels
refer to different timing slots, not different code or data. A retained-load
control can expose temporal effects without another BPF load, even when the
BPF rankings mostly persist. Fixed phase precedence does not separate elapsed
time, warming, predecessors or host scheduling.

[Phase contrasts](../../experiments/proto/bpf-private-continuation-timing-phases/paired-phase-change.csv),
[per-form phase changes](../../experiments/proto/bpf-private-continuation-timing-phases/phase-cycles.csv),
[all argument contrasts](../../experiments/proto/bpf-private-continuation-timing-phases/paired-cycles.csv)
and [all windows](../../experiments/proto/bpf-private-continuation-timing-phases/samples.csv)
retain the measurements and outliers. Forty loads admitted, 8,192 native and
8,192 BPF initial checks matched, and all 7,936 timed final snapshots matched.
Stock verifier counters and code sizes stayed paired equal; different copies
still had different entry/step/dispatch placement and some different JIT bytes.
No compiler-wide argument winner or WK admission improvement follows. The
measurement includes entry, map, private-state and timer costs, and establishes
no Linux volatile-history, fault, concurrency or field-authority proof.

Raw: `results/proto-bpf-private-continuation-timing-phases-20261010/`, covered by
the linked analysis and 26 adjacent CSVs totaling 857,987 bytes. One real KVM
run; no whole-image batch, product change or canonical artifact copy.
