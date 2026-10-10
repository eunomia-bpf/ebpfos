# A helper scratch slot became a dynamic BPF stack allocation

A fixed-size temporary allocated inside a conditional or loop can still reach the BPF backend as a dynamic stack allocation. The slot's placement and lifetime are compiler obligations distinct from its byte size.

## What happened

On 2026-10-05 [a059462d](https://github.com/eunomia-bpf/ebpfos/commit/a059462d) repaired DIV64 remainder storage. The [DIV slot record](../history/toolchain-before-end-state/p-loop-native-entries/DIV-SLOT.md) identifies `cputime_adjust` failing with `unsupported dynamic stack allocation`: MC had already lifted the instruction, but allocated its private remainder slot at the source callsite. Moving each distinct slot to the function entry preserved synchronous write-before-read and source effects. A conditional-call fixture reproduced the old failure; 200,000 defined-domain native comparisons passed. The [full unified comparison](../history/toolchain-before-end-state/p-loop-native-entries/UNIFIED.md) measured 778 to 779 compiled, with this root the only gain. Admission and composed execution stayed unmeasured. Raw: `results/p-div-slot-20261005/`, `results/p-unified-loops-20261005/`.

On 2026-10-10 WK's `001808Z` compiler lost `show_stat` to the stock stack
limit. Two exact-trip unrolls led to 33 scalar ABI packets; each entry-block
allocation stayed live until exit. Call-scoped LLVM lifetime markers restore
code generation in the identical frozen pipeline, with a maximum 384-byte
stack offset. These packets contain scalar copies, are read-only/noncaptured,
and are loaded at callee entry; no source pointer can name them. Recursive
and nested calls retain their own frames. The existing ABI suite passes;
a 24-call/nested-call control that the old pass fails to emit fits with the
new pass and matches 256/256 separate native/BPF four-vCPU KVM results.
Evidence: `results/u-packet-lifetimes-20261010.tar.gz`, retained `summary.json`.
This restores one targeted compilation; WK admission and execution of the
complete original `show_stat` remain unmeasured.

## Root cause

The report attributes the failure to non-entry alloca placement. Inference: successful opcode lifting hid a later backend storage restriction until a conditional source call exercised it.

## Options and trade-offs

An entry-block slot has a static lifetime, with frame pressure that must remain within stock constraints. Distinct slots preserve nested callsites; sharing requires a nonoverlap proof. Moving storage into shared maps or per-CPU memory adds reentrancy, IRQ and ownership obligations and is not a free fix. Inlining can remove some temporaries but increase code/proof work. Static IR placement fits [Design Compilation and P3/P4](../design.md); no source memory operation or division arithmetic needs changing.

## Decision and rule location

The lifter used static entry storage. [Design P4 and AGENTS.md safety invariant](../../AGENTS.md) require faithful lowering and unchanged limits. Division-by-zero and quotient-overflow fault cases were outside this control and remain separate obligations; 200,000 defined-domain inputs do not prove them.

## Notice it early

Compile conditional and loop callsites, inspect alloca placement after inlining, and measure the resulting frame. Separate an unsupported dynamic allocation from an oversized static frame.

## Related lessons

[Assembly stack and vectors](assembly-stack-and-vectors.md), [BPF call ABI](bpf-call-abi.md), [stack diagnostic boundary](px2-stack-diagnostic-boundary.md).
