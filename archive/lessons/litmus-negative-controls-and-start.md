# Worker overlap and weak controls matter in an ordering experiment

A memory-ordering test that never allows the weak outcome cannot distinguish a correct barrier from an ineffective or missing one.

## What happened

On 2026-10-10 [4f230e61](https://github.com/eunomia-bpf/ebpfos/commit/4f230e61) recorded the prototype workstream’s result:

The wake-only four-vCPU test observed no lost increments and no weak
store-buffering outcomes, even without barriers. A common worker start
exposed 46 native and 22 compiled weak outcomes over 10,000 trials each; both
barrier variants showed zero. Atomic counts reached 200,000 in both guests;
plain BPF increments lost 67,796 updates. These are finite observations, not
proofs. A clean relaxed control is not evidence for a barrier.

Clang 18 also canonicalized atomic add-zero to atomic OR-zero; the locked
operation remained in BPF. A separate plain fence failed code generation,
confirming the existing fence lesson. Shared locked scratch state would add
contention and is not a universal product lowering. Memory-model requirements
remain in `docs/design.md` P4/P7.
Evidence: `experiments/proto/archive/native-abi/memory-ordering/analysis.md`, compressed raw output
in `results/px3-memory-ordering-20261010-01/` and `-02/`.

## Root cause

Inference from the before/after start control: wake-only scheduling provided too little overlap to expose the forbidden outcome. Zero observations in that relaxed run supplied no barrier evidence.

## Options and trade-offs

Wake-only tests are low effort and can falsely reassure. A common start plus a genuinely relaxed negative control costs synchronization/test effort and exposes finite weak outcomes. A locked operation can preserve stronger ordering at contention cost, but it is not a universal fence lowering. P4/P7 requires the source memory model; stock admission and zero outcomes alone do not prove all interleavings or product performance.

## Decision and rule location

[Design P4/P7](../../docs/design.md) owns memory ordering and contexts; [CONTRIBUTING.md](../../CONTRIBUTING.md) keeps bounded observations distinct from proofs. This is a prototype control, not a new verifier or runtime rule.

## Notice it early

Confirm the weak control can exhibit the outcome and inspect emitted atomics before drawing a barrier conclusion. Vary overlap and retain counts/outliers.

## Related lessons

[llvm fence](llvm-fence.md), [machine flags and atomicity](machine-flags-and-atomicity.md), [performance attribution](performance-attribution.md).
