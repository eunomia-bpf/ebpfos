# Original bitmap writer closures — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**Three compiled / three stock-admitted / three running**, with no external
source implementation: `__bitmap_and`, `__bitmap_or`, `__bitmap_xor`.
Their complete leaf closures run in one compiled private-buffer driver.
Separate four-vCPU native/BPF KVM arms match **1,024 paired cases, zero
differences**. The canonical image freshly admits the exact object.

The source loops depend on their `bits` argument. The old source-write
analysis required a constant footprint and stopped before codegen. The C++
analysis now records a symbolic write when the destination derives from an
exact source-BTF integer-pointer argument and its offset is nonconstant.
The SSA destination remains the actual address expression; per-instruction
`ebpfos.source.write.symbolic` records argument, element width and write width.
The report uses `type=symbolic-bytes`, `offset/stride/count=dynamic`, never a
zero extent, invented trip count or permissive allocation declaration.

The four source eight-byte stores, their loads, loops, masks and return paths
remain. No instruction is lifted here: these source closures contain no
assembly or source callee. No loop cap, rewritten bitmap implementation,
native import, argument helper, field-access service or new L1 code is added.
Constant-negative offsets, erased addresses, pointer-valued dynamic stores,
record/union writes without an exact footprint and dynamic copy lengths still
fail analysis. Fixed footprints keep their prior report format.

The annotation grants no authority. The stock verifier judges the actual
accesses and loops in a caller whose live allocations and scalar inputs it
tracks. General kernel-field authority, independent arbitrary-size exports,
shared bitmap locking and ownership transfer remain open.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-bitmap-write-closures-20261007`, [results/u-bitmap-write-closures-20261007.tar.gz (record)](../../history/data/u-bitmap-write-closures-20261007.tar.gz.md).

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#bitmap-write-closures).
