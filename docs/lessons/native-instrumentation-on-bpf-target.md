# Native entry instrumentation survived retargeting to BPF

A native backend attribute can cause BPF code generation to request a target-specific instruction even when no inline assembly remains. Such a failure is not an unsupported source assembly operation or a stock-verifier rejection.

## What happened

On 2026-10-05 [92b0aae1](https://github.com/eunomia-bpf/ebpfos/commit/92b0aae1) and [the unified compiler record](../history/runtime-before-end-state/UNIFIED.md#2026-10-05-compiler-integration) identify `MCInst 26` as LLVM 18's `FENTRY_CALL`. Linux's `fentry-call=true` attribute survived retargeting. The baseline emitted one of 1,031 objects, with 386 first codegen failures naming that instruction. The lifter removed native CPU/patchable-entry/fentry instrumentation attributes and restored the census's early section/machine/lifting order. The combined paired result emitted 369 objects, with zero `MCInst 26` failures and no lost baseline object; 362 former instances emitted BPF, 23 reached another codegen failure and one failed earlier. No admission or execution was measured there. Raw: `results/r-unified-fentry-20261005/`; the interrupted order-only attempt remains `results/r-unified-lowering-order-20261005/INCOMPLETE.md`.

## Root cause

The retargeted module retained a native backend instrumentation request. A matched `rw_verify_area` diagnostic had no inline assembly in its final IR yet failed before attribute removal and emitted BPF afterwards. The record distinguishes that cause from the twenty remaining register-constraint errors.

## Options and trade-offs

Removing source instructions or repairing ELF afterwards would alter or conceal behavior. Removing backend-specific entry instrumentation during compiler retargeting is small compiler work and preserves the source body in the cited control. Explicit source calls and semantic effects still require faithful compilation; this repair is not permission to remove tracing or arbitrary attributes. Keeping the native attribute is faithful to the old backend option but cannot produce a BPF entry. Current [Design compilation](../design.md) requires ordinary BPF output and actual compiled call boundaries, under unchanged stock verification. No runtime speedup or admission follows from object emission.

## Decision and rule location

The C++ lifter owns native-attribute cleanup before BPF codegen. [AGENTS.md](../../AGENTS.md) prohibits bytecode hiding and false stage claims; the design owns full source fidelity. General remaining assembly/entry failures stay open.

## Notice it early

Decode the backend instruction number with the actual LLVM version, inspect target attributes and reproduce emission on IR without inline assembly. Count object emission separately from stock load and execution.
