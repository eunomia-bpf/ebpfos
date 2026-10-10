# Native call ABIs exceeded BPF registers and return forms

An unmodified Linux source prototype need not fit the BPF backend’s callable ABI. Backend failure must be handled in IR without native argument helpers or semantic truncation.

## What happened

[2c4df822](https://github.com/eunomia-bpf/ebpfos/commit/2c4df822) records LLVM’s “stack arguments are not supported” and unsupported aggregate returns. The [U round archive](../history/2026-10-10-u-imports-rounds.md), timespec and return handling, and [V ABI archive](../history/2026-10-10-v-verifier-rounds.md) preserve failures and compiler type propagation. Native wide-ABI retry experiments remain in [historical U records](../history/toolchain-before-end-state/u-imports-native/WIDE-ABI-RETRY.md).

## Root cause

BPF calls pass at most five register arguments on the studied backend; Linux’s native calling convention can use more and return aggregates. Inference: representing the IR prototype as if native ABI support transferred directly to BPF created the mismatch.

## Options and trade-offs

Inlining avoids some ABI boundaries but enlarges bodies and couples verification. Generic typed packets or output storage can preserve argument/result values, with extra loads and lifetime obligations. Native slot helpers are convenient but excluded. Compiler lowering must preserve widths, pointers, layout and ordering, then demonstrate stock acceptance and differential behavior; this costs effort but fits P2/P4/P6.

## Decision and rule location

[Design Compilation](../design.md) requires generic C++ rules; Not part of the design excludes native argument/result bridges. Pointer-return globals have a separate stock restriction.

## Notice it early

Inventory argument count and aggregate/pointer returns before codegen. Test signedness, packed layouts and actual caller/callee data flow.

## Related lessons

[pointer return globals](pointer-return-globals.md), [native caller bridges](native-caller-bridges.md), [debug type recovery](debug-type-recovery.md).
