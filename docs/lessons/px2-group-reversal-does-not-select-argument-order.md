# Reversing group order retained copy-dependent argument rankings

The [group-order prototype](../../experiments/proto/bpf-private-continuation-group-order/README.md)
kept forty stock-loaded programs and one shared map alive. Thirty-one forward
trials visited each of eight groups in rotation; thirty-one later reversed
trials moved each group to its opposite position. Within-group window orders,
inputs, warmups and controls stayed the same. Private pointer-first/last steps
used sizes 4/16; perf task cycles included user/kernel, with separate TSC ticks.

All 32 BPF median last-minus-first signs persisted, yet loads still disagreed
on the winning order. Eight of 64 BPF middle halves contained zero, for size 4
groups 3/5 in both sweeps and window orders. Keeping their point signs does
not establish a reliable winner. Group-order changes in argument contrast
contained zero in 31/32 BPF middle halves; the exception was group 6 forward
windows, size 4, +35.9 [8.6, 75.0] cycles per invocation, without a sign flip.
All 64 BPF per-form changes contained zero. Relative to group 0, all 56 BPF
argument-contrast changes excluded zero. Quartiles describe samples, not
confidence intervals or proof of zero effect.

Native medians also retained all 32 signs here; all argument-contrast change
middle halves contained zero, while two of 64 per-form changes excluded zero.
Fixed phase precedence mixes reversal with elapsed time, warming, predecessors
and host scheduling. This guest does not establish a causal reversal price,
placement as the sole cause, a universal compiler argument order or WK gain.
Alternating group orders within trials is the next timing control.

One adjusted BPF TSC window was negative after subtracting a separate empty
control: group 7, reversed groups, trial 20, forward windows, first16. Its raw
window/control were 340,934/375,540 ticks but 530,344/88,367 perf cycles, yielding
−540.7 ticks and +6,905.9 cycles per invocation. The extract retains both,
without conversion or clamping; these intervals do not diagnose the cause.

[Group-order contrasts](../../experiments/proto/bpf-private-continuation-group-order/paired-group-order-change.csv),
[per-form changes](../../experiments/proto/bpf-private-continuation-group-order/group-order-cycles.csv)
and [all windows](../../experiments/proto/bpf-private-continuation-group-order/samples.csv)
retain the observations. Forty loads admitted, 8,192 native and 8,192 BPF
initial final-state checks matched, as did all 7,936 timed final snapshots.
This includes entry, map, private-state and timer costs and establishes no
Linux volatile history, faults, concurrency or pointer write-authority proof.

Raw: `results/proto-bpf-private-continuation-group-order-20261010/`, covered by
the linked analysis and 26 adjacent CSVs totaling 878,765 bytes. One real KVM
run; no whole-image batch, product/kernel change or canonical artifact copy.
