# Moving a loop mask across the call did not remove caller-context work

Moving equivalent arithmetic across a BPF call can change arguments and instruction widths without reducing the stock verifier's work. Code size alone does not predict proof cost. This matters when choosing a function interface for independently checked code. [Prototype](../../experiments/proto/archive/native-abi/call-bound-mask-placement/analysis.md).

## What happened

On 2026-10-10 commit `28c713f3909b4caa82d58f715424ae68dcdefca6` compared eight fixtures: ascending or reversed branch masks `[1,3,7,15,23,31,47,63]`, applied in the caller or callee, with static or global linkage. Every callee retained its final `n & 63` source bound. LLVM 18.1.3/O2/BPF v3 retained one call. Moving the selected AND added a scalar argument and one callee slot: two arguments/nine slots became three/ten, while each object stayed at 71 emitted/translated slots. The selected AND changed from 64-bit caller arithmetic to 32-bit callee arithmetic before the final low-six-bit mask. [Source and results](../../experiments/proto/archive/native-abi/call-bound-mask-placement/analysis.md).

Canonical stock KVM admitted all eight, including named callee success for four globals; all 32,768 native comparisons matched. Ascending static work rose from 679 to 686 processed instructions, total/peak states from 23/20 to 24/23 and maximum states per instruction from four to five. Descending static work rose from 668 to 676, with 20/18 states unchanged. Globals stayed at 381 processed instructions and 11/11 states. JIT length fell from 372 to 371 bytes; no cycle timing ran. Raw commands, objects, logs and comparisons are compressed under `results/proto-call-bound-mask-placement-20261010/`; the [history](../history/2026-10-10-proto-call-bound-mask-placement-rounds.md) condenses the run.

## Root cause

Mask placement changes the call interface and emitted operations, although the entry's arithmetic result is equal. The static proof still depends on caller state. Whole-program statistics establish the observed cost difference, not the number of individual callee analyses. Explaining the precise verifier state path beyond those logs would be inference. [Measurements](../../experiments/proto/archive/native-abi/call-bound-mask-placement/analysis.md).

## Options and trade-offs

Caller masking uses fewer callee arguments and slots; callee masking centralizes arithmetic but adds an argument and changed proof work. Global linkage exposes an independent proof boundary, with equal measured work here, but requires an independently safe interface. Both placements preserve this fixture's pure arithmetic; neither authorizes moving Linux effects or restricting Linux inputs to the toy bound. A one-byte JIT reduction establishes size only, so choosing it for runtime performance would require timing. These choices fit the design's function safety units only after preserving the real source semantics. [Design](../../docs/design.md), [control](px2-shared-call-loop-bounds.md).

## Decision and rule location

No product pass, verifier rule, budget or WK admission changed. The prototype remains a bounded comparison under the [execution-evidence rule](../../AGENTS.md#execution-evidence); the [design](../../docs/design.md) defines proof boundaries. `28c713f3` records evidence, not a general mask-placement prescription.

## Notice it early

When moving arithmetic across calls, compare argument counts, exact body bytes, instruction widths and proof statistics together. Verify the source bound separately from the caller's branch selection. Use native comparisons to check arithmetic, and runtime measurements before claiming speed. These distinguish the effects observed in the [prototype](../../experiments/proto/archive/native-abi/call-bound-mask-placement/analysis.md).

## Related lessons

[Branch-dependent loop bounds](px2-shared-call-loop-bounds.md), [loop counter width](px2-loop-counter-width.md), [shared-call branch merging](px2-branch-call-merging.md).
