# A struct-only storage analysis missed pointer-array slots

A storage analysis that descends only through structs cannot locate pointer slots inside arrays. Array layout support must preserve distinct indices and cannot turn a dynamic exported table into closed private storage.

## What happened

The September 9 [pointer-array review](https://github.com/eunomia-bpf/ebpfos/blob/ebb3a7f7/results/source-pointer-array-20260909/README.md) added LLVM ABI stride and typed initializers for nested arrays/structs, including aggregate-zero pointers. Twenty-eight production tests covered a selected slot and host execution returning 11/29/11, while unknown indices, partial writes, out-of-bounds offsets and allocation results without lifetime evidence remained excluded. Actual v82 replay materialized zero loads: kmalloc_caches remained an exported dynamic table with no closed publication/lifetime contract. Raw results/source-pointer-array-20260909/. No new KVM or BusyBox success was claimed.

## Root cause

The type traversal omitted array elements. The record directly distinguishes repairing layout traversal from establishing closed storage/publication.

## Options and trade-offs

Leaving arrays unsupported simplifies a conservative analysis but loses valid private slots. Exact ABI-stride/index traversal adds compiler effort and preserves source offsets and initializer types. Expanding scalar-only arrays wastes work, while accepting unknown/dynamic writes could invent a closed origin. Complete producer/store/escape/lifetime facts remain required for stock-safe pointer uses and Linux fidelity. The repaired fixture supplied no whole-image admission or performance gain.

## Decision and rule location

The historical analysis supported exact nested pointer slots; dynamic kmalloc_caches authority remained open. [Design P3/P4 and Verification](../design.md) owns actual typed access and complete lifetime; [AGENTS.md Safety invariant](../../AGENTS.md) excludes scalar retagging.

## Notice it early

Inspect aggregate storage for both arrays and records, using actual element stride. Include two independent slots, unknown indices and partial updates, and report zero applicable full-image transformations honestly.
