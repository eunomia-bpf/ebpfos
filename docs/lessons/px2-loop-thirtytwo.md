# Disabling unrolling did not retain an optional one-iteration loop

An explicit source loop and a pragma disabling unrolling do not establish that the admitted program contains a loop. If its main body executes at most once, ordinary optimization can remove iteration; a reduction in stock proof work then measures several representation changes together.

## What happened

On 2026-10-10 [2ef7aaa0](https://github.com/eunomia-bpf/ebpfos/commit/2ef7aaa0) published the
[Prototype and analysis](../../experiments/proto/archive/loops/loop-thirtytwo/README.md),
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

Leaving ordinary optimization enabled preserves this pure fixture's tested results and produces less proof work here, but it cannot test stock loop handling. Widening the defined source range can retain a loop at additional code/proof cost, while changing the workload; comparing retained loops at a common bound requires another control. Suppressing optimization costs effort and can make the fixture unlike actual compiled Linux. A generic grouping pass would also have to preserve every intermediate store, fault, callback, exit and ordering effect: a scalar final-value comparison cannot justify skipping those effects. All options must use unchanged stock limits under [Design P2–P4 and Measurement](../design.md). Smaller proof counts alone establish neither faster verification nor faster execution.

## Decision and rule location

Source loops alone cannot establish that an experiment measures verifier
loop handling. These thirty-two-step admissions check code without a loop;
the proof-work reduction includes removal of the loop, arithmetic folding
and added remainder control flow. Execution cycles and verification time
were not measured. The native comparisons cover this pure scalar fixture,
not preservation of intermediate stores, faults, callbacks, early exits
or ordering in real Linux loops. No product rule or WK gain follows.
[AGENTS.md](../../AGENTS.md) and [design P2–P4 and Measurement](../design.md)
own semantic preservation, unchanged stock limits and evidence scope;
the prototype implements no product rule.

## Notice it early

Inspect the optimized named function, PHIs and branches, then count backward jumps in emitted and loaded BPF. Record the actual main bound and exercised groups before interpreting proof counts. Preserve the complete stock log, including a reported maximum of zero, instead of replacing surprising values.

## Related lessons

[Sixteen-step grouping](px2-loop-sixteen.md), [widening restores iteration](px2-loop-thirtytwo-wide.md), [unroll requests and retained loops](unroll-request-retained-loop.md), [loop counter width](px2-loop-counter-width.md).
