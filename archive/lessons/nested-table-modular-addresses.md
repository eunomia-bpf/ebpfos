# Nested table indices describe one modular address

Nested immutable arrays are not necessarily accessed with independently valid row and column indices. LLVM address arithmetic can cross a row or wrap an index while still naming a valid scalar cell; a lowering that clamps each dimension changes those accesses.

## What happened

On 2026-10-10 [abe004d0](https://github.com/eunomia-bpf/ebpfos/commit/abe004d0) extended the immutable-table pass after `inat_get_escape_attribute` and `inat_get_group_attribute` escaped its one-dimensional matcher. Nested GEPs included row-base loads with implicit trailing zeroes. Flattening removed four table reads; the bodies grew from 38 to 103 and from 43 to 432 instruction slots. The owner reports 181 host pairs, including signed/wrapped indices and lookup-dependent indices, plus 4,096 separate native/eBPF KVM pairs with no mismatches. Three globals independently admitted; whole-image gain remains pending. Evidence: `results/v-nested-tables-20261010.tar.gz`, [table idiom](../history/idioms/constant-tables.md), and [regression controls](../../tools/componentizer/idioms/test_nested_constant_tables.py).

## Root cause

The former matcher recognized only one array dimension. The nested case needs the complete offset at the LLVM GEP index width, including sign extension, scale and modular addition; logical row bounds are not a substitute for that address.

## Options and trade-offs

Keeping the original lookup preserves Linux but leaves its pointer/bounds barrier. Bounding each dimension independently is cheap but changes valid row-crossing accesses. Flattening the exact modular address preserves supported source accesses and converts reads into scalar selections or selections of original constant pointers, which the stock verifier can inspect. It costs code size and compiler effort; narrow-cell packing and limits keep expansion finite. No integer-to-pointer trust or function-table dispatch is introduced. This fits P2/P3/P4; admission does not establish P6 performance.

## Decision and rule location

The supported address calculation and selection limits live in the [immutable-table idiom](../history/idioms/constant-tables.md) and its [C++ pass](../../tools/componentizer/idioms/constant_table_loads.cpp). The [design](../../docs/design.md) remains the owner of semantic fidelity and unchanged stock verification.

## Notice it early

Test negative indices, a column crossing into an adjacent row, modular wrap, omitted trailing indices, and a second lookup whose index is produced by a first lookup. Compare the original scalar address, not just each dimension’s range. Atomic, volatile and function tables remain excluded; mutable reads use the separate rule in the [scalar-table idiom](../history/idioms/constant-tables.md).

The 2026-10-10 [record-stride counterexample](record-stride-wrap.md) has its own file: a wrapped 24-byte row stride can reach another field in row zero. Mutable record selection needs the complete-offset proof, not row selection alone.

The later [fixed-array bounds control](../../experiments/v-verifier/FIXED-ARRAY-BOUNDS-20261010.md) tests the same trap for direct scalar accesses. In a non-`inbounds` GEP into ten eight-byte cells, index `2^61 + 1` wraps to cell one; taking that index modulo ten would change the address. The access-index rule therefore requires `inbounds` or a nonwrapping signed scale established from LLVM's index bits. Both selected Linux bodies use a sign-extended 32-bit index. The 100 host comparisons include forty wide wrapping accesses left unchanged; 4,096 separate native/eBPF KVM pairs cover the supported narrow rule, with zero differences. Linux admissions remain pending WK.

[Known bits versus the exact remainder interval](known-bits-remainder-interval.md) records the separate repeat-pass failure found by this control.

## Related lessons

[constant storage address chains](constant-storage-address-chains.md), [immutable table bounds](immutable-table-bounds.md), [signed index bounds folding](signed-index-bounds-folding.md), [zero gain probes](zero-gain-probes.md).
