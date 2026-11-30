# A zero branch weight did not make the continuation unreachable

Predicted execution frequency is weaker than source reachability. An optimized branch can carry a zero weight on a continuation that valid inputs actually execute; using that weight to discard the edge or prove a loop bound would change Linux semantics.

## What happened

On 2026-10-10 [34bd2b54](https://github.com/eunomia-bpf/ebpfos/commit/34bd2b54) retained likely/unlikely metadata in the [loop likelihood control](../../experiments/proto/archive/loops/loop-branch-likelihood/analysis.md). The unlikely countdown's optimized loop weights were `(1,0)`: the true zero-count successor exited, and the false successor continued. Each unlikely fixture nevertheless matched 2,992 native KVM cases with count greater than one. The continuation remained emitted and executed. All twelve fixtures loaded on stock Linux 7.1.8 #10 with LLVM 18.1.3/O2/BPF v3, and 49,152 native comparisons matched. Raw IR, code and comparisons are in `results/proto-loop-branch-likelihood-20261010/`; the prototype's adjacent CSV records the small results.

## Root cause

The metadata expresses a likelihood estimate rather than a semantic impossibility. The zero-count condition and bounded countdown define the actual paths. The observed continued execution is a direct counterexample to treating the zero metadata as an unreachable-path assertion; no LLVM miscompilation occurred in this control.

## Options and trade-offs

Retaining all source-reachable edges preserves fidelity and lets the stock verifier analyze their actual conditions. Using the explicit bound may support a faithful generic loop transformation, with analysis effort and possible code-size cost. Dropping an edge from frequency alone is cheap but loses defined behavior. Converting a hint into an assumed runtime contract would restrict the source API and require a different design. [Design P2/P3/P4](../../docs/design.md) requires unmodified-source semantics with stock admission; this control measures no runtime speedup and establishes no general loop proof.

## Decision and rule location

No compiler rule was added. The actual source conditions remain the basis for lowering, and [Design P4](../../docs/design.md) owns semantic comparison. The prototype records the metadata and valid continuing inputs so future rules cannot mistake this estimate for a proof fact.

## Notice it early

Map branch weights to successor order, then test valid inputs that traverse every allegedly impossible edge. Retain optimized IR alongside code and execution results. A zero frequency should trigger inspection of source bounds, rather than removal of the successor.

## Related lessons

[Hints without changed BPF output](px2-loop-branch-likelihood.md), [shared-call loop bounds](px2-shared-call-loop-bounds.md), [counter direction](px2-loop-counter-direction.md), [bounded controls versus proof](switching-proof-scope.md).
