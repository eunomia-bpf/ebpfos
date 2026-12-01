# Public BPF call dumps used a different operand layout

A public translated BPF dump is not the submitted ELF instruction stream.
On the measured stock kernel, pseudo-call `imm` is a subprogram ID and
`off` is the short relative call offset. Decoding `imm` as a submitted
PC-relative call operand produces false call targets.

## What happened

The 2026-10-10 [df0a7bcb publication](https://github.com/eunomia-bpf/ebpfos/commit/df0a7bcb)
[volatile-step outlining prototype](../../experiments/proto/archive/loops/loop-volatile-outlining/analysis.md)
loaded all eight programs in unchanged stock Linux 7.1.8 #10 KVM and saved
65,536 matching native comparisons. Its initial audit then failed while
trying to match a decoded call target to BTF function offsets. The complete
raw is `results/proto-loop-volatile-outlining-20261010/`; the
[CSV](../../experiments/proto/archive/loops/loop-volatile-outlining/results.csv) records
actual call fields and targets. Initial/final readers and the correction
are retained there. No re-execution or instruction modification occurred.

Case 0's call at slot 55 has `imm=1`, `off=6`, with BTF function offsets
`[0,62]`. The mistaken target is 57; subprogram 1 starts at 62, also
`55+1+6`. Case 2's first step call at slot 69 has `imm=2`, `off=75`;
subprogram 2 starts at 145, also `69+1+75`. All public relative offsets
agree with their metadata targets in these small programs.

## Root cause

Stock `kernel/kernel/bpf/syscall.c::prepare_dump_pseudo_call` restores the
legacy dump format: it moves the subprogram ID into `imm` and places the
original relative offset into `off` when that offset fits signed 16 bits.
Otherwise it clears `off` rather than publishing a truncated offset.
The reader had applied input-bytecode arithmetic to this diagnostic
representation. The public program-info function offsets supply the
observed subprogram positions.

## Options and trade-offs

Use the stock dump format and function metadata for diagnostic call-graph
inspection, retaining raw operands. The short relative offset is a useful
cross-check here but is insufficient for distant targets when cleared.
Inspect relocated submitted bytes separately when studying actual verifier
input. Rewriting input or weakening admission to satisfy a mistaken reader
would be invalid. These are different representations, not interchangeable
proofs; the result is specific to the observed stock implementation.

Metadata-based decoding costs reader maintenance and no product instructions. Linux source semantics, actual stock acceptance and runtime speed remain those of the unchanged loaded programs; this audit correction measures none of them anew. Preserving submitted and translated representations separately fits [Design P3/P4 and Measurement](../../docs/design.md).

## Decision and rule location

Only the prototype reader changed. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest
execution evidence and unchanged verifier input/semantics;
[Design Measurement](../../docs/design.md) owns admission reporting. This adds
no product check or gate.

## Notice it early

When a dump's targets disagree with loaded function offsets, inspect the
stock dump producer before diagnosing a compiler or verifier failure.
Preserve the failed reader and complete raw; repair reporting against the
same evidence when execution itself succeeded.

## Related lessons

[Map loads in public dumps](px2-map-load-dump.md),
[loaded subprogram partition](loaded-subprogram-partition.md),
[named global attribution](global-verification-attribution.md).

The [shared-group control](px2-loop-volatile-outlining.md#px2-loop-volatile-group-outlining) uses the corrected representation and checks every reported call against loaded metadata. Its published code/proof counts remain separate from a runtime-speed measurement.
