# Repeated loads changed the argument-order cost

The same ELF, verifier counters and JIT sizes did not select an argument-order
winner in one KVM guest. Repeated loads changed the measured ranking, while
reversing windows within a load preserved its sign.

The [repeated-load prototype](../../experiments/proto/bpf-private-continuation-repeated-loads/README.md)
loads eight groups of pointer-first/last size-4/16 steps and an empty control
from one small object, keeping all forty stock loads alive. Native code and
its data stay fixed. Groups rotate over 31 trials; each uses both forward and
reversed eight-window schedules, four warmups and 64 timed repetitions.
Only the cheap 255-record hot-0 forward walk is timed.

Size-4 BPF last-minus-first medians range −335.8 to +450.9 cycles per complete
invocation. All sixteen group/order middle halves exclude zero: twelve positive
and four negative. Size-16 BPF medians range −584.9 to +472.5, with two positive,
eight negative and six zero-containing middle halves. Window reversal preserves
the median sign for both sizes in all eight groups. Relative to load 0 within trial, 24/28 BPF changes
in argument contrast have middle halves excluding zero (medians −585.7 to
+500.5); all 28 corresponding native middle halves contain zero. Per-form load
comparisons exclude zero in 49/56 BPF middle halves versus zero of 56 native.
These are descriptive quartiles, not confidence intervals or proof of causality.

All loads admit at stock budgets. Size 4/16 pair processed work remains
62,540/112,798, total states 3,202/4,675 and peak states 264/374. Each real load
has 712 slots, JIT sizes 4,119/4,120 bytes and eleven functions. Actual
entry/step/record addresses differ across groups; all 308 non-reference real
function byte strings differ from their load-0 counterparts. All seven empty
counterparts are byte-identical. Fixed ELF bytes and code size are not identical
placed machine code. Addresses and byte comparisons are retained in the CSVs.

Each program has its own map, so JIT and data placement change together. Load
timing, warming, predecessor windows and host scheduling remain confounders.
Native windows labelled by load use the same code/data and expose temporal
variation. Hardware cycles include user/kernel and exclude hypervisor; every
window is unmultiplexed. Same-kind controls cancel in argument contrasts.
Residual entry/filter, map, state and measurement costs prevent assigning the
result solely to a register, spill, predictor, code address or call instruction.
TSC ticks remain separate; the empty clocksource read supplies no identity.

All 8,192 native and 8,192 BPF single-invocation final checks match, along with
3,968 timed final snapshots after 253,952 invocations. Intermediate repetitions
are not individually checked. Twenty-three adjacent CSVs (474,412 bytes) retain
all windows/outliers and key code data; compressed raw remains at
`results/proto-bpf-private-continuation-repeated-loads-20261010/`.

Measure multiple loads before treating one argument layout as a performance
choice. A shared-map repetition would separately test the data-placement
confounder. This result establishes no Linux volatile history, fault behavior,
concurrency, lock/IRQ/RCU safety, independent pointer authority, compiler rule
or WK gain; [Design Performance and Verification](../design.md) retain those
obligations.

Related: [window reversal](px2-window-reversal-does-not-select-argument-order.md),
[argument cycles](px2-argument-order-cycles-vary-with-work.md),
[performance attribution](performance-attribution.md).
