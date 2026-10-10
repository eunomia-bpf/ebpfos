# Alternating group precedence kept copy variation and subset drift

The [interleaved-group prototype](../../experiments/proto/bpf-private-continuation-interleaved-groups/README.md)
kept forty stock-loaded programs and one shared map alive. Each of 31 trials
visited eight groups in both directions, alternating which direction ran first.
The private pointer-first/last step fixtures, sizes 4/16, cheap 255-record input,
window orders and controls stayed unchanged. Task perf cycles included user/kernel;
serialized TSC ticks remained separate.

All 32 BPF median argument-order signs persisted across group directions, yet
copies still favored different orders. Six of 64 BPF contrast middle halves
contained zero. All 32 combined group-order contrast-change middle halves
contained zero, median changes −30.5 to +30.8 cycles per invocation. This did
not extend to all temporal subsets: among the separate 16 forward-first and
15 reversed-first trials, two of 64 BPF middle halves excluded zero. Both were
forward-first/forward-window cases: group 0 size 4, +38.2 [9.2, 403.7], and
group 2 size 16, +46.3 [5.4, 274.2]. Combining precedences can conceal such
subset distributions. Small descriptive quartiles are not confidence intervals,
a causal precedence effect or a proof of timing independence.

Trial parity also controls group/window rotations and window precedence.
Alternation removes fixed sweep precedence but leaves this correlation, warming,
predecessors and host scheduling. Forty of 56 BPF changes relative to group 0
had middle halves excluding zero, versus one native comparison. Native median
signs persisted within this guest; their difference from the prior guest cannot
be attributed solely to interleaving, since placement and harness flow also
changed. No general compiler argument order or WK improvement follows.

[Combined contrasts](../../experiments/proto/bpf-private-continuation-interleaved-groups/paired-group-order-change.csv),
[precedence subsets](../../experiments/proto/bpf-private-continuation-interleaved-groups/precedence-cycles.csv)
and [all windows](../../experiments/proto/bpf-private-continuation-interleaved-groups/samples.csv)
retain the measurements. All forty loads admitted; 8,192 native and 8,192 BPF
initial final-state checks matched, as did all 7,936 timed final snapshots.
Entry, map, private-state and timer costs remain; these checks establish no
Linux volatile history, fault, concurrency or field-authority proof.

Raw: `results/proto-bpf-private-continuation-interleaved-groups-20261010/`, covered
by the linked analysis and 27 adjacent CSVs totaling 896,639 bytes. One real KVM
run; no whole-image batch, product/kernel change or canonical artifact copy.
