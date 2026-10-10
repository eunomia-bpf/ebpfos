# A helper scratch slot became a dynamic BPF stack allocation

A fixed-size temporary allocated inside a conditional or loop can still reach the BPF backend as a dynamic stack allocation. The slot's placement and lifetime are compiler obligations distinct from its byte size.

## What happened

On 2026-10-05 [a059462d](https://github.com/eunomia-bpf/ebpfos/commit/a059462d) repaired DIV64 remainder storage. The [DIV slot record](../history/toolchain-before-end-state/p-loop-native-entries/DIV-SLOT.md) identifies `cputime_adjust` failing with `unsupported dynamic stack allocation`: MC had already lifted the instruction, but allocated its private remainder slot at the source callsite. Moving each distinct slot to the function entry preserved synchronous write-before-read and source effects. A conditional-call fixture reproduced the old failure; 200,000 defined-domain native comparisons passed. The [full unified comparison](../history/toolchain-before-end-state/p-loop-native-entries/UNIFIED.md) measured 778 to 779 compiled, with this root the only gain. Admission and composed execution stayed unmeasured. Raw: `results/p-div-slot-20261005/`, `results/p-unified-loops-20261005/`.

The distinct 2026-10-10 stack-reuse failure is recorded in [scalar argument packet lifetimes](scalar-argument-packet-lifetimes.md).

The 2026-10-03 [I Steps 3–4](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md) exposed 874 native dispatch branches each allocating a four-byte counter lookup key. The arena pass spilled the large frame before later optimization; `__hrtimer_run_queues` then failed `EBUSY`, processed zero instructions, because the added allocation introduced an exclusive-map conflict. Reusing one key-zero slot per function preserved all target comparisons/calls/counters: helper consumption was synchronous. The same frozen 999-root comparison recovered that admission and retained every control object/admission, finishing 272/96 versus 257/94; no composed gain. Raw: `results/i-indirect-20261003/{step3,step3-isolated-retry,step4}/`. Inference: per-site fixed temporaries remained simultaneously live to an earlier storage pass. Reuse is valid only with the evidenced synchronous consumption; nested or escaping uses need distinct storage/lifetime analysis.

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
