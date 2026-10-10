# The generic BPF target could not emit atomic fetched results

Source atomics that return the old value require an instruction form the selected target can emit. A generic backend target can fail before verification even when a newer BPF ISA supports the operation.

## What happened

The September 8 [source atomic record](https://github.com/eunomia-bpf/ebpfos/blob/213ca7ee/results/llvm-source-atomic-execution-20260908-v72/review.md) retains the old generic-target XADD-return failure. The image driver explicitly selected BPF v3. A source-generated fixture then admitted in four-vCPU KVM, processed 66 instructions, emitted 197 JIT bytes and checked successful/failed comparisons, old values and final words 9/7. It retained exact LLVM atomics and result layouts; the complete BusyBox request still lacked pointer authority. Raw results/llvm-source-atomic-execution-20260908-v72/.

## Root cause

The selected target lacked the required fetched-result atomic emission form. The report separates ISA selection from source atomic identity, alignment and result layout.

## Options and trade-offs

Explicitly selecting a supported stock BPF ISA adds toolchain configuration effort and preserves the fetched value. A faithful compare/exchange loop is another possible lowering but needs ordering, bounds and retry/progress evidence. Discarding the old value, returning a constant or weakening atomicity changes Linux semantics. Newer ISA emission still needs the stock verifier and execution comparison; no whole-kernel performance claim follows from this fixture.

## Decision and rule location

The historical source image selected BPF v3 and recorded the actual target. [Design P2/P4](../design.md) owns complete atomic effects; [AGENTS.md Safety invariant](../../AGENTS.md) keeps stock rules unchanged.

## Notice it early

Include atomics with consumed old values, failure flags and overflow cases in the real target compile. Distinguish an instruction-selector failure from a verifier rejection.
