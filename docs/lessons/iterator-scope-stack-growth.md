# More loop coverage exceeded the BPF stack limit

Discovering additional eligible loops can increase compiler-owned storage enough to make a previously emitted Linux function fail BPF code generation. Iterator storage must follow actual simultaneous resource lifetimes.

## What happened

On 2026-10-05 [9f37180e](https://github.com/eunomia-bpf/ebpfos/commit/9f37180e) changed traversal from top-level loops to original source leaves. The [bounded-inner-loop report](../history/2026-10-10-p-planner-rounds.md#loop-inner-iterators) records the initial regression: separate iterator slots made `__zap_vma_range` exceed the BPF stack limit. Sharing one slot among disjoint leaf lifetimes, and a second slot only for two simultaneously live large-bound iterators, restored compilation. Seven thousand new native comparisons checked cleanup and non-overlap, alongside existing controls. Matching-image KVM replay stayed 791 emitted/22 admitted; all 22 admitted objects were byte-identical. The 18→19 running difference was an unchanged provider being called, not compiler gain. Raw: `results/p-inner-iterators-20261005.tar.gz`, including the initial failure and final correction.

## Root cause

The source report identifies storage allocated per discovered loop rather than per concurrent lifetime. Inference: extending traversal exposed resource pressure hidden by the earlier exclusion of nested loops.

## Options and trade-offs

Keeping only top-level loops avoids the new frame cost but misses useful bounded inner loops. Separate slots simplify lowering but waste stack on mutually exclusive lifetimes. Lifetime-based slot reuse costs CFG and cleanup analysis, preserves source predicates and stock limits, and reduces private storage without runtime copying. Sharing across overlapping or suspended scopes is unsound. Raising stack budgets is excluded. Today's compiled runtime still needs faithful iterator cleanup and typed continuation state; the historical native-entry replay supplies no complete kernel closure or performance result.

## Decision and rule location

[Design Compilation and Execution](../design.md) require faithful compiled steps and source effects. [AGENTS.md](../../AGENTS.md) prohibits budget increases and limits execution claims to real KVM evidence. The historical slot repair is a compiler technique, not a new repository rule.

## Notice it early

Compare frame size before and after expanding candidate coverage. Test sibling leaves, nested loops, bypasses, breaks and returns, and assert no two live iterator scopes use the same storage.
