# Nested table indices describe one modular address

Nested immutable arrays are not necessarily accessed with independently valid row and column indices. LLVM address arithmetic can cross a row or wrap an index while still naming a valid scalar cell; a lowering that clamps each dimension changes those accesses.

## What happened

On 2026-10-10 [abe004d0](https://github.com/eunomia-bpf/ebpfos/commit/abe004d0) extended the immutable-table pass after `inat_get_escape_attribute` and `inat_get_group_attribute` escaped its one-dimensional matcher. Nested GEPs included row-base loads with implicit trailing zeroes. Flattening removed four table reads; the bodies grew from 38 to 103 and from 43 to 432 instruction slots. The owner reports 181 host pairs, including signed/wrapped indices and lookup-dependent indices, plus 4,096 separate native/eBPF KVM pairs with no mismatches. Three globals independently admitted; whole-image gain remains pending. Evidence: `results/v-nested-tables-20261010.tar.gz`, [table idiom](../idioms/constant-tables.md), and [regression controls](../../tools/componentizer/idioms/test_nested_constant_tables.py).

## Root cause

The former matcher recognized only one array dimension. The nested case needs the complete offset at the LLVM GEP index width, including sign extension, scale and modular addition; logical row bounds are not a substitute for that address.

The next continuation found separately formed row/cell addresses in
`base64_encode` and dense `{i32, i32}` record fields in `HUF_selectDecoder`.
Collecting the entire GEP chain and checking actual storage offsets removes
nine and four loads respectively. The bodies grow 132→1,068 and 27→458
instruction slots; the 32-word scalar selection limit is unchanged.
The added host control covers 1,290 defined addresses, including negative
constant offsets and wrapped row crossing, with eight exclusions.
Evidence: `results/v-type-next-20261010.tar.gz`; full admission gains await WK.

## Options and trade-offs

Keeping the original lookup preserves Linux but leaves its pointer/bounds barrier. Bounding each dimension independently is cheap but changes valid row-crossing accesses. Flattening the exact modular address preserves supported source accesses and converts reads into scalar selections or selections of original constant pointers, which the stock verifier can inspect. It costs code size and compiler effort; narrow-cell packing and limits keep expansion finite. No integer-to-pointer trust or function-table dispatch is introduced. This fits P2/P3/P4; admission does not establish P6 performance.

## Decision and rule location

The supported address calculation and selection limits live in the [immutable-table idiom](../idioms/constant-tables.md) and its [C++ pass](../../tools/componentizer/idioms/constant_table_loads.cpp). The [design](../design.md) remains the owner of semantic fidelity and unchanged stock verification.

## Notice it early

Test negative indices, a column crossing into an adjacent row, modular wrap, omitted trailing indices, and a second lookup whose index is produced by a first lookup. Compare the original scalar address, not just each dimension’s range. Keep mutable, atomic, volatile and function tables outside the supported rule.

## Related lessons

[immutable table bounds](immutable-table-bounds.md), [signed index bounds folding](signed-index-bounds-folding.md), [zero gain probes](zero-gain-probes.md).
