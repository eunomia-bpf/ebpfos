# Resident copies of one BPF object reversed the timing comparison

The [WK concurrent Git measurement](../../experiments/eval/git-crc-concurrent-20261021/analysis.md) also changes the resident-copy population when concurrency increases. Its first schedule always used worker0 for one job; the corrected schedule balances all4 singleton workers and all6 pairs. Eight actual KVM guests remain in the [CSV](../../experiments/eval/git-crc-concurrent-20261021/results.csv), with the earlier schedule marked separately. The corrected four-job source-pack runs cost0.973–1.058x native-source time; this range crosses parity. Scheduling, active copies and shared-host timing prevent isolated bottleneck or JIT-placement attribution.

Repeated timing samples from one loaded program can understate variation relevant to loading and replacing components. Copies of identical BPF code can reverse a comparison even when each copy has a narrow timing spread.

Read first: equal ELF bytes, verifier work or code size cannot choose a general
performance winner, and a stable sign within one loaded copy can disagree
with another copy. Measure the actual placed code and resources, pair trials,
retain all samples and separate hardware cycles from TSC ticks. Descriptive
quartiles are not confidence intervals; final snapshots do not observe every
intermediate operation. The controls below establish no universal argument
order, isolated CPU cause or whole-kernel speed claim.

The original resident-copy comparison follows. Related controls are retained
in this file with their complete evidence and trade-offs:

- [Workload and step-size variation](#px2-argument-order-cycles-vary-with-work).
- [Reversed windows with fixed code](#px2-window-reversal-does-not-select-argument-order).
- [Repeated loads with separate maps](#px2-repeated-loads-change-argument-cost).
- [Repeated loads with one shared map](#px2-shared-data-does-not-remove-load-variation).
- [Two phases without reloading](#px2-retained-load-ranking-across-phases).
- [Reversed group order](#px2-group-reversal-does-not-select-argument-order).
- [Alternating group precedence](#px2-alternating-group-precedence-keeps-copy-variation).
- [More recurrence work](#px2-more-recurrence-work-obscures-step-argument-ranking).
- [Longer warmup](#px2-longer-warmup-widens-heavy-bpf-contrasts).

The [EV281 filesystem measurement](../../experiments/eval/overhead/current-cohort-analysis.md)
repeats the loaded-copy warning on real Linux callers: identical get_next_ino
ELF inputs produce 60/130 ns medians versus 55 ns native, with unchanged
254-byte JIT roots and 83 processed verifier instructions. Retain both +5/+75 ns
gaps; selecting the faster copy cannot establish a few-nanosecond compiler
price. Source global state, contexts, placement and history remain unisolated.
The same full 281-entry cohort has 0.922–1.005x BusyBox and 1.660–1.814x accounting
costs; one favorable entry/workload cannot replace the complete matrix. Raw:
`results/ev-eval-20261016-23/`.

## What happened

[7bc1f721](https://github.com/eunomia-bpf/ebpfos/commit/7bc1f721), the [JIT load-placement prototype](../../experiments/proto/archive/performance/jit-load-placement/README.md),
kept eight copies of each cold-path variant resident in one unchanged stock
KVM guest on 2026-10-10. It rotated copy order and alternated inline/outlined
order for 101 paired rounds per copy in each of three input cohorts. All
16 loads passed; all 4,848 timed sums matched the native arithmetic oracle.

Within a variant, BPF/JIT sizes and instruction sequences were identical
apart from reported address operands. Verifier work was also identical for
all its copies. Code, loop alignment, private-frame and map placement varied.
The same all-error workload gave paired outlining savings from −18.793 to
+9.918 hardware cycles per input. Hot-only results ranged from −1.008 to
+2.037 cycles. Every copy's middle-half paired range excluded zero, but the
sign changed between copies. A narrow within-copy spread did not capture the
much larger between-copy spread.

## Root cause

Observed code, loop, map and private-frame placement changed between copies while instruction shapes and verifier work stayed fixed. The data do not separate those placements from prediction or temporal effects; attributing the reversal to one mechanism would be inference beyond the experiment.

The previous [cold-frame control](px2-cold-outlining-proof-work.md) varied
batch size and guest together. This control holds those fixed and still
reverses the comparison. It does not isolate code alignment from branch
prediction, private-stack/map placement or temporal effects; host scheduling
and frequency remain uncontrolled. No causal alignment rule or universal
call cost follows from it.

## Options and trade-offs

Sampling one loaded copy is cheap and describes its conditional timing distribution, but misses the observed between-copy variation. Keeping resident copies and rotating order costs small diagnostic memory and additional measurements without changing stock verification or source arithmetic. Controlling code placement, scratch placement and branch form individually would require further experiments; editing generated bytecode would violate the product design. Neither this diagnostic nor a native comparison establishes a universal call price or product speed. These choices fit [Design P4/P6 and Measurement](../../docs/design.md).

## Decision and rule location

Compare separately compiler output, verifier work and execution timing.
Repeating samples of one load can understate the uncertainty relevant to
component loading/replacement. Retaining actual JIT placement and sampling
resident copies is a small diagnostic; it grants no admission or performance
claim for real Linux functions. Current obligations stay in
[design.md](../../docs/design.md) (P3/P6) and [AGENTS.md](../../AGENTS.md) (execution
evidence); see also [performance attribution](performance-attribution.md).
Raw: `results/proto-jit-load-placement-20261010/`, compressed.

## Notice it early

Retain exact JIT bytes and addresses, measure more than one resident load, and report variation within and between loads. Check the arithmetic oracle on every batch; a stable local sign is insufficient when other copies reverse it.

## Related lessons

[Cold outlining](px2-cold-outlining-proof-work.md), [performance attribution](performance-attribution.md), [zero-stack JIT frames](px2-jit-zero-stack-frames.md).


## px2-argument-order-cycles-vary-with-work

### Argument-order cycles vary despite equal verifier work

Equal verifier counters and stack frames do not predict execution cycles.
Changing argument placement can affect a complete invocation differently
across step sizes and between native and BPF execution.

#### What happened

On 2026-10-10 [60f9f7ce9](https://github.com/eunomia-bpf/ebpfos/commit/60f9f7ce971c5018b712626b44c77371cf97cfc1)
published the six-form cycle comparison. Its nineteen CSVs retain every
sample, control, admission, code comparison and final-state check.

The [argument-cycles prototype](../../experiments/proto/archive/loops/bpf-private-continuation-argument-cycles/README.md)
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
authority, a compiler rule or WK gain. [Design Performance and Verification](../../docs/design.md)
retain those obligations. Reversing window order with the same loaded code is
a separate test of timing-order sensitivity.

#### Root cause

Stock counters summarize checking work, whereas cycles include actual native
or JIT code and the full entry/state/dispatch path. Code differs despite equal
frames and counters. The observed sign changes establish that these counters
cannot choose an order. They do not identify which move, spill or placement
caused a difference. Uncontrolled host load/code addresses and separate windows
remain limits, not assigned causes. [Paired data and scope](../../experiments/proto/archive/loops/bpf-private-continuation-argument-cycles/README.md).

#### Options and trade-offs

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
report. [Design Performance](../../docs/design.md) requires measured overhead while
retaining Linux effects and stock semantics.

#### Decision and rule location

The [timing prototype](../../experiments/proto/archive/loops/bpf-private-continuation-argument-cycles/README.md)
keeps both orders, every sample and separate hardware cycles/TSC ticks. The
existing [performance design](../../docs/design.md) owns the measurement obligation;
no product ABI rule follows. Middle halves are descriptive distributions,
not statistical significance or guarantees for future replays.

#### Notice it early

Compare paired trials across cheap/heavy workloads and multiple step sizes.
Keep actual perf enabled/running durations, missing clocksource identity,
controls, code shape and final-check scope. A matching snapshot after 64
invocations does not observe every intermediate repetition.
[Samples and execution extracts](../../experiments/proto/archive/loops/bpf-private-continuation-argument-cycles/README.md).

#### Related lessons

[Argument-swap counters](px2-argument-swap-keeps-private-step-work.md),
[performance attribution](performance-attribution.md),
[native continuation costs](px2-native-continuation-size-and-cost.md).


## px2-window-reversal-does-not-select-argument-order

### Reversing timing windows did not select an argument order

Holding loaded code fixed while reversing measurement order answers a narrower
question than reproducing a placement result across guests.

#### What happened

On 2026-10-10 [3db723cc0](https://github.com/eunomia-bpf/ebpfos/commit/3db723cc02113cb73b128739566a8cad9348981b)
published the unchanged-code schedule comparison below, with LLVM 18.1.3/BPF v3
and the actual canonical #10 guest identity in its producer report.

The [window-order prototype](../../experiments/proto/archive/loops/bpf-private-continuation-window-order/README.md)
keeps six admitted pointer-first/last steps loaded in one stock Linux 7.1.8 #10
KVM guest. Step sizes are 1/4/16, with identical private-state work within each
pair. Each trial measures both rotating forward and exactly reversed sequences
of twelve native/BPF forms. Schedule precedence alternates across 31 trials.
Actual JIT code/addresses and native code remain fixed between schedules.

For the cheap hot-0 forward walk, last-minus-first BPF medians are
+9.4/+766.3/−368.0 in forward windows and −104.1/+729.1/−348.0 in reversed
windows. The size-4 and size-16 signs survive reversal, with both middle halves
wholly positive and negative respectively. Yet those signs oppose the
[preceding guest](px2-resident-jit-timing-spread.md#px2-argument-order-cycles-vary-with-work), despite twelve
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

#### Root cause

The experiment fixes each form's loaded code/address between schedules, but
not host scheduling, warmup or predecessor history. Reversal surviving within
one guest therefore cannot explain signs that fail to reproduce across guests.
The [twelve matching code/check tables and paired windows](../../experiments/proto/archive/loops/bpf-private-continuation-window-order/README.md)
establish the measured distinction, without isolating a cause. Quartile overlap
does not prove that ordering has no effect.

#### Options and trade-offs

The inferred measurement choices are one schedule, alternating reversed
schedules with fixed code, or repetitions across independent loaded copies.
One schedule costs least but cannot expose within-run ordering sensitivity.
The paired reversal costs windows and controls while keeping code addresses
fixed; it does not reproduce placement between guests. Repeated loads cost
more guest work and can vary code/data placement together, requiring those
confounders to remain explicit. None changes source effects, stock permission
or budgets. [Design P4/P6 and Performance](../../docs/design.md) requires comparable
native/BPF workloads before selecting a layout. Adjusted full-invocation
costs include distinct native/BPF entry paths, not isolated call prices.

#### Decision and rule location

The [timing harness/report](../../experiments/proto/archive/loops/bpf-private-continuation-window-order/README.md)
retains both schedules, actual loaded addresses, every sample and per-trial
contrasts. The existing [performance design](../../docs/design.md) owns the obligation;
no product argument-order preference follows. Cross-guest non-reproduction
remains reported rather than erased by a favorable within-guest control.

#### Notice it early

Hold code fixed while reversing windows, alternate which schedule runs first,
and compare contrasts within each trial. Check actual addresses when comparing
guests; retain code/check equality and differences in the harness/history.
Keep unknown clocksource and snapshot scope explicit. [Samples and paired
contrasts](../../experiments/proto/archive/loops/bpf-private-continuation-window-order/README.md).

#### Related lessons

[Performance attribution](performance-attribution.md),
[argument-swap verifier work](px2-argument-swap-keeps-private-step-work.md).


## px2-repeated-loads-change-argument-cost

### Repeated loads changed the argument-order cost

The same ELF, verifier counters and JIT sizes did not select an argument-order
winner in one KVM guest. Repeated loads changed the measured ranking, while
reversing windows within a load preserved its sign.

#### What happened

On 2026-10-10 [7f9a83e12](https://github.com/eunomia-bpf/ebpfos/commit/7f9a83e1221d8e8cea3cd54119f5e17c5eb7fe36)
published this eight-group comparison. The [producer](../../experiments/proto/archive/loops/bpf-private-continuation-repeated-loads/README.md)
retains LLVM 18.1.3/BPF v3, canonical #10 guest and hardware/control identities.

The [repeated-load prototype](../../experiments/proto/archive/loops/bpf-private-continuation-repeated-loads/README.md)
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
or WK gain; [Design Performance and Verification](../../docs/design.md) retain those
obligations.

#### Root cause

Each independent load places new JIT functions and a new map while leaving ELF
bytes, stock counters and JIT sizes fixed. Native group labels instead repeat
the same code/data. These facts and observed sign changes establish that fixed
object/counter equality cannot choose the fastest argument order. They do not
assign the changes to placement alone. [Loaded bytes/addresses and complete
timing contrasts](../../experiments/proto/archive/loops/bpf-private-continuation-repeated-loads/README.md).

#### Options and trade-offs

The inferred measurement choices are one favorable load, multiple resident
copies, or a further repetition with shared data. One load is cheap but hides
the observed ranking variation. Resident repeated loads add map/code memory
and timing work; they expose load variation while changing code and data
together. Sharing a map could separate that factor but is only a next question
here and needs controlled entry/map behavior. Forcing a universal physical
argument order from these samples supplies no reliable cost advantage.
Both orders preserve this fixture's reads/stores and unchanged stock admission.
[Design P4/P6](../../docs/design.md) requires source fidelity and measured performance,
without changing budgets. Entry/filter, dispatch and measurement effects stay
inside costs; this is neither an isolated call price nor a kernel-wide ratio.

#### Decision and rule location

The [repeated-load report and 23 CSVs](../../experiments/proto/archive/loops/bpf-private-continuation-repeated-loads/README.md)
retain all forty admissions, actual code addresses and each group/order sample.
The existing [performance design](../../docs/design.md) owns measured cost; no compiler
rule follows. The data-lane record's earlier pending assessment is superseded
by this completed producer, not another KVM run.

#### Notice it early

Compare placed function bytes/addresses as well as ELF and JIT sizes. Keep
each map identity, temporal native controls, paired group contrasts and
both schedules. State the single-workload scope and distinguish final timed
snapshots from intermediate replay histories. [Actual admission, code and
timing extracts](../../experiments/proto/archive/loops/bpf-private-continuation-repeated-loads/README.md).

#### Related lessons

[Window reversal](px2-resident-jit-timing-spread.md#px2-window-reversal-does-not-select-argument-order),
[argument cycles](px2-resident-jit-timing-spread.md#px2-argument-order-cycles-vary-with-work),
[performance attribution](performance-attribution.md).


## px2-shared-data-does-not-remove-load-variation

### Shared data did not remove load-dependent argument costs

Different data maps were not necessary for argument-order timing variation.
The shared-map run kept all repeated recurrence bodies byte-identical, while
loaded entry/dispatch code and measured argument rankings still varied.

#### What happened

On 2026-10-10 [e339a15c](https://github.com/eunomia-bpf/ebpfos/commit/e339a15c09d8db059b1ca5ed5bff19e2bbfbab42)
published the following control using LLVM 18.1.3/BPF v3, unchanged native C
flags and one-vCPU/4-GiB canonical Linux 7.1.8 #10 KVM on AMD EPYC 7R12.

The [shared-map prototype](../../experiments/proto/archive/loops/bpf-private-continuation-shared-map-loads/README.md)
repeats eight groups of pointer-first/last size-4/16 steps and empty from one
small ELF. The first object creates data; the next 39 use libbpf's normal
`bpf_map__reuse_fd`. Actual kernel map IDs show all objects use ID 3 (array,
4-byte key, 6,448-byte value, one entry). All 32 real programs reference only
that map; empties reference none. Native code/data stay fixed. Thirty-one
trials rotate groups and use forward/reversed window schedules, four warmups
and 64 timed repetitions. Only the cheap 255-record hot-0 forward walk is timed.

BPF size-4 last-minus-first medians span −276.9 to +394.7 cycles per invocation.
All sixteen middle halves exclude zero: six positive and ten negative. Size-16
medians span −694.4 to +490.2, with six positive, eight negative and two
zero-containing middle halves. Reversing windows preserves median signs for
both sizes in every group. Relative to group 0 within trial, 18/28 BPF changes
in argument contrast exclude zero (medians −932.3 to +550.3), versus one of
28 native comparisons. Per-form load costs exclude zero in 49/56 BPF and 1/56
native middle halves. These are descriptive quartiles, not confidence intervals.

All forty loads admit with unchanged stock counters: size 4/16 processed work
62,540/112,798, total states 3,202/4,675 and peak states 264/374. Each real load
has 712 slots and JIT bytes 4,119/4,120. Among non-reference copies, all 224
recurrence functions, seven empties and one step are byte-identical to load 0;
83 other real functions differ. Entry/step/record addresses differ across
groups. The recurrence code equality removes one observed code difference,
not the caller/dispatch placement or its physical execution context.

#### Root cause

The varying map addresses of separate loads were not necessary for varying
argument costs. The [code/map observations](../../experiments/proto/archive/loops/bpf-private-continuation-shared-map-loads/README.md)
remove that difference while retaining placed entry/dispatch differences.
Assigning the remaining cost to one CPU mechanism would be an inference
unsupported by these controls.

Hardware perf cycles include user/kernel, exclude hypervisor and show no
multiplexing. TSC ticks remain separate and the empty clocksource read supplies
no identity. Same-kind controls cancel in argument contrasts; residual entry,
map, state and measurement costs remain. Code placement, predecessors, warming,
load timing and host scheduling do not isolate one CPU mechanism. The preceding
[separate-map guest](px2-resident-jit-timing-spread.md#px2-repeated-loads-change-argument-cost) also changed
actual placement and harness code; its timing differences cannot be attributed
solely to map sharing.

All 8,192 native and 8,192 BPF single-invocation final checks match, as do 3,968
timed final snapshots after 253,952 invocations. Intermediate repetitions are
not individually checked. Twenty-four adjacent CSVs (475,110 bytes) retain
all windows/outliers and key map/code data; compressed raw remains at
`results/proto-bpf-private-continuation-shared-map-loads-20261010/`.

#### Options and trade-offs

These measurement choices are inferred from the [producer](../../experiments/proto/archive/loops/bpf-private-continuation-shared-map-loads/README.md).
Separate maps reproduce the previous loading recipe but vary code and data
placement together. Reusing one actual map adds libbpf/map-ID observations and
controls that difference without editing recurrence code. Retaining multiple
loads costs guest memory and keeps placement confounders; two phases without
reload test temporal repetition separately. Picking a compiler argument order
from one load is cheaper and unsupported by the opposite rankings here.
None changes Linux source, field authority or stock budgets; this fixture's
performance observations establish neither an isolated call price nor a
whole-kernel ratio. [Design Performance, P4 and Measurement](../../docs/design.md)
requires those scopes and later actual source/whole-image evidence.

#### Decision and rule location

Neither equal ELF/counters/sizes nor a shared map selects a general argument
layout. Two timing phases with the same loaded code/map would separately test
repetition stability. Final snapshots establish no Linux volatile history,
faults, concurrency, lock/IRQ/RCU safety, independent pointer authority, compiler
rule or WK gain; [Design Performance and Verification](../../docs/design.md) retain
those obligations.

The [C++ harness](../../experiments/proto/archive/loops/bpf-private-continuation-shared-map-loads/bench.cpp)
owns map reuse, actual resource observations and timing schedules; its report
and adjacent CSVs own this experiment. [Design Measurement](../../docs/design.md) owns
runtime comparisons. No product argument-order rule or admission gain is taken.

#### Notice it early

Inspect actual map IDs and each program's referenced maps, rather than the ELF
map names alone. Compare placed JIT bytes and addresses along with verifier
work and sizes. Pair arguments within trials, rotate groups and reverse window
order; retain native fixed-code timing slots and all outliers. Separate sampled
quartiles from confidence intervals and final snapshots from full histories.

#### Related lessons

[Retained-load timing phases](px2-resident-jit-timing-spread.md#px2-retained-load-ranking-across-phases),
[window reversal](px2-resident-jit-timing-spread.md#px2-window-reversal-does-not-select-argument-order),
[performance attribution](performance-attribution.md).


## px2-retained-load-ranking-across-phases

### Retained BPF loads can preserve rankings across timing phases

Repeating a timing phase without reloading code separates one source of
variation from load-dependent effects, but persistent sampled rankings still
do not select a universal compiler argument order or isolate a CPU cause.

#### What happened

On 2026-10-10 [013e57ad](https://github.com/eunomia-bpf/ebpfos/commit/013e57ada4835e999c3cd8cb682587059e5633d7)
published the following LLVM 18.1.3/BPF v3 control on one-vCPU/4-GiB canonical
Linux 7.1.8 #10 KVM, AMD EPYC 7R12, with unchanged stock limits and JIT.

The [two-phase prototype](../../experiments/proto/archive/loops/bpf-private-continuation-timing-phases/README.md)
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

#### Root cause

Fixed native code/data did not show the same median-sign stability: seven of
32 argument comparisons flipped between phases; three contrast-change and
two per-form phase-change middle halves excluded zero. Native group labels
refer to different timing slots, not different code or data. A retained-load
control can expose temporal effects without another BPF load, even when the
BPF rankings mostly persist. Fixed phase precedence does not separate elapsed
time, warming, predecessors or host scheduling.

[Phase contrasts](../../experiments/proto/archive/loops/bpf-private-continuation-timing-phases/paired-phase-change.csv),
[per-form phase changes](../../experiments/proto/archive/loops/bpf-private-continuation-timing-phases/phase-cycles.csv),
[all argument contrasts](../../experiments/proto/archive/loops/bpf-private-continuation-timing-phases/paired-cycles.csv)
and [all windows](../../experiments/proto/archive/loops/bpf-private-continuation-timing-phases/samples.csv)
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

The [saved preparation assessment](../history/data/proto-bpf-private-continuation-timing-phases-20261010.md)
predates the completed producer interpretation. Its pending-ranking statement
remains an earlier snapshot, not a contrary executed result or another run.

#### Options and trade-offs

These choices are inferred from the [two-phase recipe](../../experiments/proto/archive/loops/bpf-private-continuation-timing-phases/README.md).
Reloading between phases changes code/map placement along with elapsed time.
Keeping descriptors and one map alive costs resident memory and excludes that
reload difference. Fixed phase precedence is simple and still mixes warming,
predecessors and scheduling; further order controls cost additional runs and
remain future work at this source boundary. Choosing one argument layout from
stable signs in one guest ignores that its retained groups disagree. Source
fixtures and stock rules remain unchanged, fitting [Design P3/P4/P6 and Measurement](../../docs/design.md).
Measured windows include entry/filter, map/state and timer work, not isolated
calls. More repetitions supply observations, not a general stability proof.

#### Decision and rule location

The [C++ harness](../../experiments/proto/archive/loops/bpf-private-continuation-timing-phases/bench.cpp)
owns descriptor lifetime, shared data and schedules; the report/CSVs own these
bounded cycle results. [Design Performance and Measurement](../../docs/design.md) owns
actual Linux/native comparisons. No compiler-wide argument choice, independent
pointer contract or whole-image admission gain follows.

#### Notice it early

Keep code/map descriptors alive across phases and record that no reload occurred.
Compare argument contrasts and per-form costs separately, including fixed native
timing slots. Retain sign changes and every quartile/outlier. Check final-state
agreement without treating unobserved intermediate replays as tested histories.

#### Related lessons

[Shared-map loads](px2-resident-jit-timing-spread.md#px2-shared-data-does-not-remove-load-variation),
[repeated loads](px2-resident-jit-timing-spread.md#px2-repeated-loads-change-argument-cost),
[performance attribution](performance-attribution.md).


## px2-group-reversal-does-not-select-argument-order

### Reversing group order retained copy-dependent argument rankings

The [group-order prototype](../../experiments/proto/archive/loops/bpf-private-continuation-group-order/README.md)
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

[Group-order contrasts](../../experiments/proto/archive/loops/bpf-private-continuation-group-order/paired-group-order-change.csv),
[per-form changes](../../experiments/proto/archive/loops/bpf-private-continuation-group-order/group-order-cycles.csv)
and [all windows](../../experiments/proto/archive/loops/bpf-private-continuation-group-order/samples.csv)
retain the observations. Forty loads admitted, 8,192 native and 8,192 BPF
initial final-state checks matched, as did all 7,936 timed final snapshots.
This includes entry, map, private-state and timer costs and establishes no
Linux volatile history, faults, concurrency or pointer write-authority proof.

Raw: `results/proto-bpf-private-continuation-group-order-20261010/`, covered by
the linked analysis and 26 adjacent CSVs totaling 878,765 bytes. One real KVM
run; no whole-image batch, product/kernel change or canonical artifact copy.


## px2-alternating-group-precedence-keeps-copy-variation

### Alternating group precedence kept copy variation and subset drift

The [interleaved-group prototype](../../experiments/proto/archive/loops/bpf-private-continuation-interleaved-groups/README.md)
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

[Combined contrasts](../../experiments/proto/archive/loops/bpf-private-continuation-interleaved-groups/paired-group-order-change.csv),
[precedence subsets](../../experiments/proto/archive/loops/bpf-private-continuation-interleaved-groups/precedence-cycles.csv)
and [all windows](../../experiments/proto/archive/loops/bpf-private-continuation-interleaved-groups/samples.csv)
retain the measurements. All forty loads admitted; 8,192 native and 8,192 BPF
initial final-state checks matched, as did all 7,936 timed final snapshots.
Entry, map, private-state and timer costs remain; these checks establish no
Linux volatile history, fault, concurrency or field-authority proof.

Raw: `results/proto-bpf-private-continuation-interleaved-groups-20261010/`, covered
by the linked analysis and 27 adjacent CSVs totaling 896,639 bytes. One real KVM
run; no whole-image batch, product/kernel change or canonical artifact copy.


## px2-more-recurrence-work-obscures-step-argument-ranking

### More recurrence work obscured private-step argument ranking

The [work-count prototype](../../experiments/proto/archive/loops/bpf-private-continuation-work-count/README.md)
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

[Paired contrasts](../../experiments/proto/archive/loops/bpf-private-continuation-work-count/paired-cycles.csv),
[paired work changes](../../experiments/proto/archive/loops/bpf-private-continuation-work-count/paired-work-change.csv),
[work costs](../../experiments/proto/archive/loops/bpf-private-continuation-work-count/work-cycles.csv)
and [every timing window](../../experiments/proto/archive/loops/bpf-private-continuation-work-count/samples.csv)
retain the data. All twenty loads admitted, 8,192 native and 8,192 BPF initial
final-state checks matched, and all 7,936 timed final snapshots matched. This
establishes no Linux volatile history, fault, concurrency, field authority or
WK improvement.

Raw: `results/proto-bpf-private-continuation-work-count-20261010/`, covered by the
linked analysis and 28 adjacent CSVs totaling 964,668 bytes. One real KVM run;
no whole-image batch, product/kernel change or canonical artifact copy.


## px2-longer-warmup-widens-heavy-bpf-contrasts

### Longer warmup widened most heavy BPF argument contrasts

The [heavy-work warmup prototype](../../experiments/proto/archive/loops/bpf-private-continuation-heavy-warmup/README.md)
kept twenty stock-loaded programs and one map alive. The same 255-record walk,
112 recurrence iterations per record, seeds and closed eight-target set ran
with four or 64 warmup invocations. Four groups of pointer-first/last private
steps at sizes 4/16 plus empties ran both group and window directions in each
of 31 trials. Warmup/group precedence alternated together with trial parity.
Task hardware cycles included user/kernel; TSC ticks remained separate.

Increasing warmup did not generally narrow the BPF last-minus-first cost
comparison: 25/32 middle-half widths widened. Median width at size 4 went
603.6 → 901.8 cycles per invocation, size 16 went 589.0 → 1,049.2. These are
medians of sixteen matched distribution widths per size, not paired timing
change medians or confidence intervals. Native narrowed in 27/32 comparisons,
yet 26/32 median argument-order signs flipped, versus 13/32 BPF. Narrower
spread alone did not retain a point ranking. The [paired quartiles](../../experiments/proto/archive/loops/bpf-private-continuation-heavy-warmup/paired-cycles.csv)
retain every case, including zero-spanning middle halves.

Four of 32 BPF paired warmup-induced contrast changes had middle halves
excluding zero, two positive/two negative; all change medians ranged −1,246.6
to +1,102.1 cycles. Native had thirteen, seven positive/six negative, with
medians −2,419.9 to +2,714.7. Separately, 43/64 absolute BPF warmup-cost
changes had positive middle halves, but this cannot establish a relative
argument-order benefit. [Actual paired changes](../../experiments/proto/archive/loops/bpf-private-continuation-heavy-warmup/paired-warmup-change.csv)
and [absolute changes](../../experiments/proto/archive/loops/bpf-private-continuation-heavy-warmup/warmup-cycles.csv)
keep those different questions separate.

Two warmup counts establish neither convergence nor a universal threshold.
More calls change execution history; trial parity also controls group precedence
and correlated window rotations. Host scheduling/frequency, predecessors and
placement remain uncontrolled. No cache/prediction cause, preferred compiler
argument order, Linux volatile/fault/concurrency proof or WK improvement follows.
A useful next control varies timed batch length at fixed warmup.

The successful guest preceded a post-run extraction failure: all twenty loads
admitted, 4,096 native and 4,096 BPF initial final-state checks matched, and
all 7,936 timed final snapshots matched. Its first complete CSV export totaled
1,001,995 bytes and failed the size assertion. Constant recurrence/target/walk
settings moved out of aggregate rows; they remain in the execution summary,
and every sample/control remains. Final 28 CSVs total 990,514 bytes. Executed
fixtures/controller stayed unchanged; the repaired reporter regenerated from
the same raw, without a guest retry. Original/repaired snapshots and failure
log are retained. Numeric field widths also consume a CSV budget; row counts
alone did not predict this limit.

Raw: `results/proto-bpf-private-continuation-heavy-warmup-20261010/`, covered by
the linked analysis and adjacent CSVs. One real KVM run; no whole-image batch,
product/kernel change or canonical artifact copy.


## px2-heavy-batch-length

### Longer timed batches did not select a stable argument order

The [heavy-batch prototype](../../experiments/proto/archive/loops/bpf-private-continuation-heavy-batches/README.md)
retained fifteen stock-loaded programs and one shared map: three groups of
pointer-first/last private steps at sizes 4/16 plus empties. The same shuffled
255-record forward walk with 112 recurrence iterations per record ran after
64 warmups, timed for sixteen or 64 invocations. Every trial ran both lengths,
group directions and window directions, with length/group precedence sharing
trial parity. Perf cycles counted user/kernel; TSC ticks remained separate.
Fresh empty controls matched each window's length. Last-minus-first divided
by that length before the four-window within-trial length comparison, avoiding
a mismatched common-baseline weight or subtraction of summary medians.

Thirteen of 24 BPF contrast middle-half widths narrowed; eleven widened.
Median size-4 width changed 1,109.6 → 874.6 cycles per invocation, while size
16 changed 279.4 → 922.9. Native narrowed in sixteen of 24 cases. BPF median
argument-order signs flipped in 12/24 cases, native in 5/24. Four BPF paired
length-change middle halves excluded zero (two positive/two negative), all
reversed-group cases; all 24 native change middle halves contained zero.
[Paired quartiles](../../experiments/proto/archive/loops/bpf-private-continuation-heavy-batches/paired-cycles.csv)
and [within-trial changes](../../experiments/proto/archive/loops/bpf-private-continuation-heavy-batches/paired-length-change.csv)
retain the distinct distributions. Widths are medians of twelve distribution
widths per size, not confidence intervals or paired timing-change medians.

Two lengths do not establish convergence, a preferred argument order or an
isolated CPU cause. Rotations, history, placement and host scheduling/frequency
remain uncontrolled. More repetitions can narrow a spread while changing its
point ranking. This extends the same timing-attribution problem recorded above;
no new product rule is introduced. The coordinator ends this measurement-method
series here; next prototypes address WK core verifier limits and list/tree
writer construction facts rather than another timing refinement.

All fifteen loads admitted; 3,072 native and 3,072 BPF initial final-state
checks matched, as did all 5,952 timed final snapshots after their actual
16/64 invocations. No Linux volatile/fault/concurrency or WK improvement follows.
Raw `results/proto-bpf-private-continuation-heavy-batches-20261010/` is covered
by the linked analysis and 28 adjacent CSVs totaling 742,393 bytes. One real KVM
run; no whole-image batch, product/kernel change or canonical artifact copy.

The 2026-10-15 [task-reader comparison](../../experiments/proto/archive/performance/sched-task-body-cost/analysis.md) retains three resident copies of each checked form. Proof-only and explicitly NULL-simplified forms have byte-identical JIT bodies, yet one condition differs by about 0.29 ns; identical native control code sometimes rises from 2.14 to 3.34 ns. Its same-guest controls retain the resulting negative differences, alongside separate native KVM timing. The measured 0.56–1.51 ns baseline reduction accompanies 46 fewer JIT bytes, but smaller differences between identical forms cannot be assigned to a compiler optimization. Ordered TSC, real-task input checks and 75,840 windows do not isolate address placement or shared-host scheduling. Raw: `results/proto-sched-task-body-cost-20261015-01/`.


The [October15 scalar-global views](../../experiments/proto/archive/performance/sched-scalar-global-views/analysis.md) repeat this trap while keeping the complete135-function object. Separate KVM guests move an unchanged arithmetic control by1.25ns; its recorded JIT bytes are identical. Alternating both resident objects and native controls in one guest keeps the changed getters' median savings0.94ns (copy medians0.63–0.94ns), while unchanged avg_vruntime still reverses between−0.63 and+0.63ns across copies. Native-control paired medians stay zero. The adjacent paired distributions and compressed unchanged-jit.json.gz retain those distinctions; the result does not assign a universal branch price.


## A separate range branch reduced bytes without reducing the pooled cost

The [scheduler per-CPU check-cost prototype/CSVs](../../experiments/proto/archive/performance/sched-percpu-check-cost/README.md) records two unchanged-image KVM runs on October16:483840 timed calls,78 successful two-function loads,18 executed error controls and6 invalid-bound caller refusals. The checked selector adds0.234–1.172ns paired medians in the first run,0.313–0.938ns in the three-form comparison; per-copy additions span0–1.25ns. A separate range branch reduces503→489 worker JIT bytes and113→111 native instructions but improves no pooled index median: two tie and two lose0.305/0.547ns. One copy at index1 favors the smaller form by0.625ns. The ordinary caller and original GS ADD stay; default rejection also changes the decision-tree pivot and block layout. This is not an isolated branch price or a full Linux scheduler body cost. Compare within each guest, retain loaded instructions and all copies, and do not promote the smaller form from byte count alone. Raw: `results/proto-sched-percpu-check-cost-20261016-01/` and `-02/`.


The [independent WK current-cohort readback/CSVs](../history/wk-runs/wk-runtime-progress-20261015/ev23-readback.md) reproduces all7,808 spans and four filesystem comparisons from actual retained samples. Identical get_next_ino ELF inputs have130/60ns copy medians against55ns native;keep both copies and the+5..75ns range rather than selecting the faster placement. Its ordinary-only whole-command ratios preserve accounting1.660–1.814x separately from observed/counting arms. Scheduler per-call cost remains unmeasured despite60 observed scheduler names;entry coverage is not timing coverage. No compiler-causal price follows from the source-identical spread.

The [agent calibration-reuse order control](../../experiments/eval/agent-evolution/task-agent-reuse-order/analysis.md) changes consumption order0→1→2 versus2→1→0 in two new KVM boots using one identical controller/calibration and the same graph load order. Both refuse the first cold task and keep two warm ones. Copy indices0 and2 reverse their keep decisions and observed episode-benefit signs;these are fresh instances/addresses across boots,so this associates the outcome with position without proving a placement or warmup cause. Complete first episodes lose1.029/0.941s against the faster native neighbor,while four warm episodes save1.105–1.568s. Per-boot signed totals remain+1.384/+1.747s after those cold losses and one final teardown charge;prior calibration creation remains excluded. A positive old-copy timing cannot be treated as a stable per-symbol property or bypass fresh admission/local checking. All1,062 checks and12 graph releases pass across20,131,200 allocation units;all signed short/native tails remain in the CSVs. Raw:`results/wk-task-agent-reuse-order-20261017T105750Z/`.

The [loaded-scalar specialization study/CSV](../../experiments/eval/loaded-scalar-specialization/analysis.md) compares a real syscall's11-instruction general policy0 path with a5-instruction guarded path(whole bodies18/20),with matched inputs and CLOCK_MONOTONIC. Forward whole-syscall medians52.921/54.075ns favor unchanged;reverse88.411/53.013ns favor specialization,but that guest's native windows range51.898–147.341ns. Unchanged/native ratios span0.988–1.704×,so neither the smaller hot path nor the faster reverse copy establishes a causal near-zero/negative overhead or reproducible native-relative application gain. The separate counted guest confirms1,001,828 compiled entries with0 peer/native-phase hits;timing noise must not erase execution evidence or promote it into speedup. Raw:`results/wk-loaded-scalar-20261017T225617Z/`;all failed calibration and native brackets remain in the extracts.

## Named sessions can publish more than one actual loaded copy

The [October18 VMA caller composition](../../experiments/eval/agent-evolution-memory-20261018/callers/analysis.md)
loads original and cap64 provider versions of the same two callers. The shared
session reader initially refuses: it compares every E9 destination with the
first loaded address. The saved failure is
`results/wk-agent-evolution-memory-20261018T212833Z/caller-composition/initial-reader-single-target-refusal.txt.gz`.
The four successful loader receipts and actual function export tables establish
four distinct destinations. The shared reader now compares each publication
with its own successful load and exported address; a function name alone cannot
identify a loaded copy. Missing copy records, changed targets and failed loads
are negative controls. This repairs evidence attribution, adds no call-path
operation and supplies no timing or cross-copy performance claim.
