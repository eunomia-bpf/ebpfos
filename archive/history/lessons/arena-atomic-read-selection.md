# A zero-delta atomic read selected a rejected arena instruction

A source expression intended to read through an atomic update can compile to a different atomic opcode when its operand becomes constant. Acceptance of one emitted instruction does not establish acceptance or semantic equivalence of the source idiom in general.

## What happened

The [arena atomic record](../toolchain-before-end-state/arena-compat-probes/arena-atomic-rmw.md) reports 2026-10-01 KVM controls with Clang 18.1.3 and 19.1.1: increment/decrement worked, while a relaxed `__atomic_load_n` failed backend selection with `AtomicLoad`. Clang 19 changed literal fetch-add zero into fetch-or zero; the verifier rejected it with `BPF_ATOMIC stores into R2 arena is not allowed`. A runtime zero retained fetch-add and worked under both compilers. Four guest workers returned all 400 distinct old values and the expected final value in the recorded contention controls. Evidence: [39492355](https://github.com/eunomia-bpf/ebpfos/commit/39492355), [d4bac108](https://github.com/eunomia-bpf/ebpfos/commit/d4bac108), `results/arena-atomic-{constantzero-final-clang19,dynamiczero-final-clang19,dynamiczero-final-clang18,stress-clang18,stress-clang19}-20261001/`.

## Root cause

The report identifies different instruction selection and arena atomic acceptance. Inference: a one-expression probe obscured separate backend, verifier and memory-ordering obligations. Fetch-add zero is a read-modify-write, not the tested relaxed load.

## Options and trade-offs

Keeping the operand dynamic diagnoses instruction selection but is not a product fix. Replacing every read with an atomic update can add ordering, contention and write effects; native value equality alone cannot justify it. Faithful compiler lowering must preserve source width and ordering using supported BPF operations or the design's single-instruction KOperations, with additional proof and emission work. Raising budgets or relaxing atomic checks supplies no solution. Arena compatibility itself was [retired](../../../docs/design.md).

## Decision and rule location

[Design P3/P4 and Performance](../../../docs/design.md) require unchanged stock admission, source ordering and measured code cost. This backend finding remains specific to the recorded compiler versions; general atomic-load compilation remains an obligation, not a universally demonstrated impossibility.

## Notice it early

Inspect emitted opcodes for constant and runtime operands. Separate compilation from loading, and ordering-sensitive controls from a successful numeric counter.

## Related lessons

[Machine effects and atomics](../../lessons/machine-flags-and-atomicity.md), [arena confinement](arena-confinement.md), [LLVM fence](../../lessons/llvm-fence.md).
