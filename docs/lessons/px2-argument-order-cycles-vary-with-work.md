# Argument-order cycles vary despite equal verifier work

Equal verifier counters and stack frames do not predict execution cycles.
Changing argument placement can affect a complete invocation differently
across step sizes and between native and BPF execution.

## What happened

On 2026-10-10 [60f9f7ce9](https://github.com/eunomia-bpf/ebpfos/commit/60f9f7ce971c5018b712626b44c77371cf97cfc1)
published the six-form cycle comparison. Its nineteen CSVs retain every
sample, control, admission, code comparison and final-state check.

The [argument-cycles prototype](../../experiments/proto/bpf-private-continuation-argument-cycles/README.md)
times six admitted private steps at sizes 1/4/16, pairing pointer-first and
pointer-last five-argument interfaces. Source reads, stores, state and call
ceilings remain unchanged. LLVM 18.1.3/BPF v3 runs in one stock Linux 7.1.8 #10
KVM guest with one CPU reporting AMD EPYC 7R12, verifier budgets unchanged.

For a cheap 255-record hot-0 forward walk, BPF last-minus-first paired median
cycles are −232.0/−884.0/+350.4 at sizes 1/4/16. Their middle halves are
−252.7 to −214.3 / −917.8 to −863.4 / +304.5 to +376.2. Native differences
are −52.1/+204.2/+307.9, with the first middle half containing zero. Across
eight workloads, 6/24 BPF and 11/24 native order comparisons have middle halves
containing zero. All cheap BPF-minus-native gaps have positive middle halves;
heavy gaps include both signs and 12/24 middle halves containing zero. No
argument order or native/BPF ratio is selected for general kernel code.

Each timing window replays four warmups and 64 invocations, over 31 rotating
rounds. Hardware perf cycles include user/kernel and exclude hypervisor;
enabled/running durations show no multiplexing. Native controls call an empty
function and BPF controls run getpid through an attached empty BPF program.
Same-kind controls cancel in within-trial argument differences; native gaps
subtract each kind's own control. TSC ticks remain separate. The clocksource
read is empty and its identity remains unobserved. Host activity, actual code
placement and warmup history are uncontrolled. Remaining entry/filter, map
access, state and measurement effects prevent isolating a register, spill,
predictor or call-instruction price. All samples/outliers are retained; none
has negative adjusted cycles/ticks.

All six forms and the empty control admit. Real pair counters reproduce
123,852/62,540/112,798 processed work, total states 2,766/3,202/4,675 and peak
states 246/264/374. Loaded slots stay 692/712, frames entry 24 and step 8/24,
while argument registers and JIT/native code differ. Forty-visit forms are
not loaded. All 24,576 native and 24,576 BPF single-invocation final checks
match over counts 0–255; all 2,976 timed final snapshots match after 190,464
timed invocations. Intermediate timed repetitions are not individually checked.
The report and 19 adjacent CSVs cite compressed raw at
`results/proto-bpf-private-continuation-argument-cycles-20261010/`.

Measure timing as well as stock admission before treating interface layout
as a performance choice. Final snapshots do not establish Linux volatile
read/write history, faults, concurrency, lock/IRQ/RCU safety, independent pointer
authority, a compiler rule or WK gain. [Design Performance and Verification](../design.md)
retain those obligations. Reversing window order with the same loaded code is
a separate test of timing-order sensitivity.

## Root cause

Stock counters summarize checking work, whereas cycles include actual native
or JIT code and the full entry/state/dispatch path. Code differs despite equal
frames and counters. The observed sign changes establish that these counters
cannot choose an order. They do not identify which move, spill or placement
caused a difference. Uncontrolled host load/code addresses and separate windows
remain limits, not assigned causes. [Paired data and scope](../../experiments/proto/bpf-private-continuation-argument-cycles/README.md).

## Options and trade-offs

The inferred implementation choices are either physical argument order or a
workload-specific choice after measuring admitted code. Both preserve this
fixture's source effects and stock admission; neither has a consistent cycle
advantage. Selecting by verifier counters is inexpensive but supplies no
execution-cost comparison. Rotating paired windows with same-kind controls
costs measurement effort and reduces some ordering/baseline effects; it does
not isolate a call instruction or remove placement and host noise. Native and
BPF controls have different entry paths, so their adjusted gap is a complete
fixture comparison, not a kernel performance ratio. Reversing order with the
same loaded code is a useful further control, not an executed result in this
report. [Design Performance](../design.md) requires measured overhead while
retaining Linux effects and stock semantics.

## Decision and rule location

The [timing prototype](../../experiments/proto/bpf-private-continuation-argument-cycles/README.md)
keeps both orders, every sample and separate hardware cycles/TSC ticks. The
existing [performance design](../design.md) owns the measurement obligation;
no product ABI rule follows. Middle halves are descriptive distributions,
not statistical significance or guarantees for future replays.

## Notice it early

Compare paired trials across cheap/heavy workloads and multiple step sizes.
Keep actual perf enabled/running durations, missing clocksource identity,
controls, code shape and final-check scope. A matching snapshot after 64
invocations does not observe every intermediate repetition.
[Samples and execution extracts](../../experiments/proto/bpf-private-continuation-argument-cycles/README.md).

## Related lessons

[Argument-swap counters](px2-argument-swap-keeps-private-step-work.md),
[performance attribution](performance-attribution.md),
[native continuation costs](px2-native-continuation-size-and-cost.md).
