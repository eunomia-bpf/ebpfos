# Disabling unrolling did not retain an optional one-iteration loop

An explicit source loop and a pragma disabling unrolling do not establish that the admitted program contains a loop. If its main body executes at most once, ordinary optimization can remove iteration; a reduction in stock proof work then measures several representation changes together.

## What happened

On 2026-10-10 [2ef7aaa0](https://github.com/eunomia-bpf/ebpfos/commit/2ef7aaa0) published the
[Prototype and analysis](../../experiments/proto/archive/loops/loop-thirtytwo/analysis.md),
[eight-row CSV](../../experiments/proto/archive/loops/loop-thirtytwo/results.csv), raw
`results/proto-loop-thirtytwo-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM.

Both source fixtures have a 32-bit countdown and an explicit loop with
unrolling disabled. Source count remains 0–63. Grouping sixteen steps
permits 0–3 main iterations; grouping thirty-two permits only 0–1.
LLVM eliminates the latter loop. Its optimized named function has six
scalar selects, no PHIs and no IR branches. BPF has six forward conditional
branches and zero backward jumps; the sixteen-step control retains the i32
countdown and a backward jump. A source pragma disabling unrolling does
not require retention of a loop that executes at most once. No particular
LLVM pass is identified by this observation.

All eight caller-mask/linkage cases load and match 32,768 native inputs;
all thirty-two remainders and nonzero main groups are exercised per case.
Ascending static processed instructions fall 192→186, total/peak states
20/18→17/16, with maximum states per instruction unchanged at four.
Reversed statics fall 201→165, states 19/19→15/15, maximum three→one.
Independently verified globals fall 134→124, states 12/12→10/10, maximum
one→zero as reported by the complete stock log. No stock limit is reached.

The optional thirty-two-step main group folds to one multiply/add selected
by count bit 32. Its BPF prefix uses ten slots instead of fourteen; the
new sixteen-step remainder branch costs nine, so callee slots grow 46→51,
whole-program slots 108→113 and JIT bytes 526→556. Caller bytes match
across grouping before relocation, static/global callee pairs match, and
loaded callee bytes match emitted.

## Root cause

The source bound permits at most one thirty-two-step main iteration, and the optimized IR and emitted BPF contain no loop. This identifies the representation change; no particular LLVM pass or verifier pruning decision is established. The recurrence also folds to one multiply/add, so grouping and loop removal are not isolated causes of the proof-work delta.

## Options and trade-offs

Leaving ordinary optimization enabled preserves this pure fixture's tested results and produces less proof work here, but it cannot test stock loop handling. Widening the defined source range can retain a loop at additional code/proof cost, while changing the workload; comparing retained loops at a common bound requires another control. Suppressing optimization costs effort and can make the fixture unlike actual compiled Linux. A generic grouping pass would also have to preserve every intermediate store, fault, callback, exit and ordering effect: a scalar final-value comparison cannot justify skipping those effects. All options must use unchanged stock limits under [Design P2–P4 and Measurement](../../docs/design.md). Smaller proof counts alone establish neither faster verification nor faster execution.

## Decision and rule location

Source loops alone cannot establish that an experiment measures verifier
loop handling. These thirty-two-step admissions check code without a loop;
the proof-work reduction includes removal of the loop, arithmetic folding
and added remainder control flow. Execution cycles and verification time
were not measured. The native comparisons cover this pure scalar fixture,
not preservation of intermediate stores, faults, callbacks, early exits
or ordering in real Linux loops. No product rule or WK gain follows.
[CONTRIBUTING.md](../../CONTRIBUTING.md) and [design P2–P4 and Measurement](../../docs/design.md)
own semantic preservation, unchanged stock limits and evidence scope;
the prototype implements no product rule.

## Notice it early

Inspect the optimized named function, PHIs and branches, then count backward jumps in emitted and loaded BPF. Record the actual main bound and exercised groups before interpreting proof counts. Preserve the complete stock log, including a reported maximum of zero, instead of replacing surprising values.

## Related lessons

[Sixteen-step grouping](px2-loop-sixteen.md), [widening restores iteration](px2-loop-thirtytwo.md#px2-loop-thirtytwo-wide), [unroll requests and retained loops](unroll-request-retained-loop.md), [loop counter width](px2-loop-counter-width.md).

<a id="px2-loop-thirtytwo-wide"></a>

<a id="px2-loop-thirtytwo-wide-an-extra-count-bit-restored-iteration-and-increased-proof-work"></a>

# An extra count bit restored iteration and increased proof work

A fixed group size does not fix the compiled loop or its proof cost. Adding one allowed count bit can cross the at-most-one-iteration boundary, restoring a backward jump and increasing stock verifier work even when machine-code size changes little.

<a id="px2-loop-thirtytwo-wide-what-happened"></a>

## What happened

On 2026-10-10 [6c7cfcdf](https://github.com/eunomia-bpf/ebpfos/commit/6c7cfcdf) published the
[Prototype and analysis](../../experiments/proto/archive/loops/loop-thirtytwo-wide/analysis.md),
[eight-row CSV](../../experiments/proto/archive/loops/loop-thirtytwo-wide/results.csv), raw
`results/proto-loop-thirtytwo-wide-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM.

The [preceding control](px2-loop-thirtytwo.md) eliminated a thirty-two-step
source loop whose main count was 0–1. Keeping the group size and source
unroll pragma, but permitting counts 0–127, restores an i32 countdown
bounded 0–3. Wide caller masks add bit 64 to each original mask; the callee
mask changes 63→127. The narrow optimized callee has six selects, no PHIs
or IR branches and no BPF backward jump. The wider callee has five selects,
i64/i32/i64 PHIs, two IR branches and one backward jump. Its continuing
main iteration uses five BPF instructions with the same folded recurrence
constants; restoring the loop adds four callee slots, 51→55.

All eight programs load and match 65,536 native comparisons. Identical raw
inputs are interpreted using each variant's count semantics. Each wide
case reaches count 127, includes 4,096 counts above 63 and exercises group
counts 0/1/2/3 on 3,584/512/3,584/512 comparisons. This establishes that the
restored extra iterations execute in the test, beyond compiler diagnostics.

Ascending static processed instructions increase 186→280 (50.5%),
total/peak states 17/16→26/24, with maximum states per instruction still
four. Reversed statics increase 165→212 (28.5%), states 15/15→19/17 and
maximum one→four. Independently verified globals increase 124→141 (13.7%),
states 10/10→13/13 and reported maximum zero→one. Whole-program slots grow
113→117 and JIT bytes 556→565. No stock limit is reached. Static/global
callee and caller pairs match before relocation; narrow/wide pairs differ;
loaded callee bytes match emitted.

<a id="px2-loop-thirtytwo-wide-root-cause"></a>

## Root cause

The wider bound permits three main iterations instead of one; optimized PHIs and an actual BPF backward jump reappear. This observed change explains why the wider control again exercises iteration. The workload, caller masks and callee bound vary together, so the counts establish neither an individual pruning decision nor the relative cost of sixteen/thirty-two groups at a common wider bound.

<a id="px2-loop-thirtytwo-wide-options-and-trade-offs"></a>

## Options and trade-offs

Keeping the narrow count is cheap but measures optional straight-line work. Widening it retains iteration and checks more defined inputs at greater proof cost. Comparing group sizes at the same wide bound would separate that question with additional fixture and KVM effort. For Linux, lowering must preserve all defined iterations and intermediate memory, fault and callback effects; narrowing a real count to recover the cheaper result would change semantics. Keeping ordinary optimization and stock limits fits [Design P2–P4 and Measurement](../../docs/design.md). Nine more JIT bytes alongside 14–51% more processed work is a fixture observation, not a runtime or verifier-time regression measurement.

<a id="px2-loop-thirtytwo-wide-decision-and-rule-location"></a>

## Decision and rule location

A fixed step-group size does not imply a fixed loop representation or proof
cost. The extra count bit crosses the at-most-one-iteration boundary and
adds 14–51% processed work here despite only nine extra JIT bytes. Caller
ordering still matters for statics. The workload, caller ranges and callee
bound vary together; these counts identify neither an individual pruning
decision nor the relative cost of sixteen/thirty-two groups at a common
wider bound. Cycles and verification time were not measured. Pure scalar
comparisons do not justify transformations of intermediate stores, faults,
callbacks, exits or ordering in Linux loops. No product rule or WK gain
follows. [CONTRIBUTING.md](../../CONTRIBUTING.md) and
[design P2–P4 and Measurement](../../docs/design.md) own semantic preservation,
unchanged stock limits and evidence scope. The prototype supplies no product lowering.

<a id="px2-loop-thirtytwo-wide-notice-it-early"></a>

## Notice it early

Track the source/caller masks, maximum executed count and each main-group count separately. Inspect optimized and loaded loop form after a bound changes; compare processed instructions and state counts independently of instruction/JIT size. A narrow/wide comparison needs each variant's defined native semantics.

<a id="px2-loop-thirtytwo-wide-related-lessons"></a>

## Related lessons

[Optional loop removal](px2-loop-thirtytwo.md), [sixteen-step proof-work reversal](px2-loop-sixteen.md), [global caller bounds](px2-global-loop-caller-bounds.md), [proof work repeated across calls](px2-repeated-loop-proof-work.md).
