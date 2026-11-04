# Optimization reconstructed an unsupported dynamic copy intrinsic

Expanding a memory intrinsic before optimization does not guarantee that the BPF backend receives the expanded loops. LLVM can recognize those loops and recreate memcpy or memmove, whose overlap contracts also differ. The [fixed local suffix repair](../../experiments/p-asm-files/local-suffix-clears-20261021/analysis.md) keeps the complete byte window and zero-length bypass while using one absolute array index; both intrinsic and already-expanded forms need the same source bound.

## What happened

The [complete copy-lowering record](../history/toolchain-before-end-state/kfifo-postcodegen/COPY-LOWERING.md) reports 2026-10-01 LLVM 19.1.1 rejecting dynamic memcpy in unchanged `__kfifo_in/out`; generic expansion emitted objects. Inlining and O2 reintroduced memcpy, so the diagnostic reapplied expansion after optimization. The [lifecycle record](../history/toolchain-before-end-state/kfifo-lifecycle/README.md) reports the 256-byte map carrier reconstructing eight memmove calls; disabling loop idioms did not remove them in that diagnostic. An overlap-aware forward/backward lowering matched 4,352 native cases and 4,352 KVM map-copy cases on 2026-10-02. Larger lifecycle objects then hit the stock processed-instruction limit. Raw: `results/kfifo-memcpy-20261001/`, `results/kfifo-lifecycle-dispatch256map-20261002/`, `results/kfifo-memmove-{semantics,overlap-local}-20261002/`.

## Root cause

The reports identify loop-idiom recognition after the first expansion. Inference: pass-local success was mistaken for a property of the final backend input. Ordinary alias analysis could also prove stack/map copies disjoint and turn source memmove into memcpy.

## Options and trade-offs

Disabling optimization globally sacrifices code quality and did not fix the recorded case. Lowering unsupported intrinsics at the proper final compiler point preserves useful O2 work but must respect overlap, volatility, address spaces and full length. Byte loops increase instructions and proof work; a justified single-instruction KOperation may reduce copying cost under [Design Performance](../../docs/design.md). Neither a length cap nor post-codegen rewriting preserves the required source semantics. Codegen success still leaves stock bounds and proof budgets to satisfy.

## Decision and rule location

[Design Compilation/P4 and Not part of the design](../../docs/design.md) require generic C++ lowering and prohibit bytecode repairs and per-call staged copies. The historical experiment recipes were retired; general copy lowering remains an ongoing compiler obligation.

## Notice it early

Inspect final IR after the complete optimization order. Include overlapping, disjoint, zero-length and volatile controls, then test actual stock loads separately from native arithmetic equivalence.

## Related lessons

[Optimizer effect attributes](optimizer-attributes-effects.md), [bounded I/O continuation](loop-caps-short-io.md), [target selection before a pass](target-triple-before-specific-pass.md).

## Volatile memory transfers

The current LLVM18 BPF producer still rejected a large volatile C aggregate
assignment as an unsupported `memcpy` libcall. The existing loop pass had
excluded volatile intrinsics. LLVM's memcpy/memset utilities retain volatile
accesses, but its LLVM18 overlap-aware memmove utility emitted ordinary loads
and stores. The shared pass now expands volatile transfers and restores the
flag only on the memmove utility's newly generated accesses. Existing memory
operations beside the intrinsic retain their original flags. The corrected
[focused PoC](../../experiments/p-compiler/c5-volatile-memory/analysis.md)
retains the original backend refusal and flag-loss failure, object/host
controls, and actual native/trusted-JIT KVM comparison. This supplies no general
MMIO protocol, atomicity or verifier proof.
