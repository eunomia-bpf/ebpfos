# Disabling unrolling did not retain an optional one-iteration loop

[Prototype and analysis](../../experiments/proto/loop-thirtytwo/README.md),
[eight-row CSV](../../experiments/proto/loop-thirtytwo/results.csv), raw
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

Source loops alone cannot establish that an experiment measures verifier
loop handling. These thirty-two-step admissions check code without a loop;
the proof-work reduction includes removal of the loop, arithmetic folding
and added remainder control flow. Execution cycles and verification time
were not measured. The native comparisons cover this pure scalar fixture,
not preservation of intermediate stores, faults, callbacks, early exits
or ordering in real Linux loops. No product rule or WK gain follows.
[AGENTS.md](../../AGENTS.md) and [design P2–P4 and Measurement](../design.md)
own semantic preservation, unchanged stock limits and evidence scope;
LS owns the lesson index.
