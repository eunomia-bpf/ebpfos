# Seeing a callee did not remove its call-boundary spills

Knowing a callee’s body does not guarantee that a retained BPF call becomes cheaper. The calling convention can still force live values into spill storage.

## What happened

On 2026-10-10 [cda58973](https://github.com/eunomia-bpf/ebpfos/commit/cda58973) compared opaque, visible-noinline and ordinarily inlined variants with four/sixteen volatile inputs needed after an effectful call. The [report](../../experiments/proto/archive/performance/callee-visibility/analysis.md) records identical opaque/visible caller BPF bytes before relocation, 16/120-byte frames and 2/15 spill pairs despite stronger inferred visible-body attributes. Inlining removed all spill storage and saved paired medians 7.777/10.058 hardware cycles per iteration over 101 rounds. All six entries admitted on canonical stock `2d3e88d9f` KVM and all 606 timed sums/final writes matched the arithmetic oracle. Raw: `results/proto-callee-visibility-20261010/`. Retained-call visibility savings straddled zero; this measured no kernel-source admission gain.

## Root cause

The fixture still needed the return value before mixing live inputs, and retained calls still used the BPF preserved-register convention. Effect visibility did not remove those constraints.

## Options and trade-offs

Visible retained calls preserve shared code with analysis effort and can help other optimizations, but supplied no measured benefit here. Inlining removes the ABI boundary with code-size/scheduling trade-offs. Grouping hot edges inside components permits that choice; splitting by names alone may prevent it. P2/P4/P6 require faithful effects, actual allocation and measured costs with stock semantics unchanged. This volatile fixture proves neither a universal visibility limitation nor an isolated per-spill price.

## Decision and rule location

[Design Components and Performance](../../docs/design.md) own grouping/inlining of hot edges. The prototype adds no compiler special case or admission rule.

## Notice it early

Inspect optimizer remarks, inferred attributes and caller bytes before attributing savings to visibility. Compare retained-call and inlined variants separately.

## Related lessons

[px2 call live value spills](px2-call-live-value-spills.md), [px2 jit zero stack frames](px2-jit-zero-stack-frames.md), [performance attribution](performance-attribution.md).
