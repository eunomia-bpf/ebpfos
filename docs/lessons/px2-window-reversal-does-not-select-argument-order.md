# Reversing timing windows did not select an argument order

Holding loaded code fixed while reversing measurement order answers a narrower
question than reproducing a placement result across guests.

The [window-order prototype](../../experiments/proto/bpf-private-continuation-window-order/README.md)
keeps six admitted pointer-first/last steps loaded in one stock Linux 7.1.8 #10
KVM guest. Step sizes are 1/4/16, with identical private-state work within each
pair. Each trial measures both rotating forward and exactly reversed sequences
of twelve native/BPF forms. Schedule precedence alternates across 31 trials.
Actual JIT code/addresses and native code remain fixed between schedules.

For the cheap hot-0 forward walk, last-minus-first BPF medians are
+9.4/+766.3/−368.0 in forward windows and −104.1/+729.1/−348.0 in reversed
windows. The size-4 and size-16 signs survive reversal, with both middle halves
wholly positive and negative respectively. Yet those signs oppose the
[preceding guest](px2-argument-order-cycles-vary-with-work.md), despite twelve
matching admission/code/check tables. Some JIT addresses, the harness and
measurement history changed between guests; the cause is not isolated.

Four-window contrasts measure reversal's change in the last-minus-first
difference within trial, so each schedule's same-kind control cancels. All
24 BPF and 23/24 native contrast changes have middle halves containing zero.
The native heavy hot-7 random size-16 exception is +493.4 [+287.8, +2,378.6]
cycles per invocation. All 48 BPF per-form order-cost middle halves also
contain zero. Across schedules, median signs flip in 2/24 BPF and 4/24 native
argument comparisons. Quartiles are not confidence intervals or a proof that
order is irrelevant; these distributions do not select a universal layout.

Timing includes user/kernel hardware perf cycles, with enabled/running equal
for all windows. TSC ticks remain separate; the clocksource read is empty and
its identity unobserved. Controls are native empty calls and getpid with an
attached empty BPF program, with four warmups and 64 timed repetitions. Residual
entry/filter, map, private-state and timer costs remain; host scheduling,
predecessor windows and warming do not establish one CPU mechanism.

All seven loads admit at unchanged stock budgets. All 24,576 native and 24,576
BPF final single-invocation checks match, as do 5,952 timed final snapshots
after 380,928 invocations. Intermediate timed repetitions are not individually
observed. Every window and outlier remains in 21 adjacent CSVs (623,178 bytes)
and compressed raw at `results/proto-bpf-private-continuation-window-order-20261010/`.

Measure within-run order contrasts and retain cross-run non-reproduction when
assessing an interface layout. Neither small-code timings nor final snapshots
establish Linux volatile history, faults, concurrency, lock/IRQ/RCU safety,
independent pointer authority, a compiler rule or WK gain. [Design Performance
and Verification](../design.md) retain those obligations. Repeated loads of
the same object would separately test sensitivity to code placement.

Related: [performance attribution](performance-attribution.md),
[argument-swap verifier work](px2-argument-swap-keeps-private-step-work.md).
