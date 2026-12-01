# Constant pointer offsets

Assembly lifting represents machine registers as integers. LLVM consequently
sees read-only table loads through `inttoptr(ptrtoint(table) + offset)` and
does not fold them even after an exact-count loop is unrolled. The observed
AVX permutation pilot then spills beyond the stock BPF 512-byte stack limit.
Raw controls are in `results/p-asm-avx-opt-probes-20261007/`.

The C++ pass `constant_pointer_offsets.cpp` recovers a pointer plus a constant
byte offset from integer pointer round trips. It handles constant additions
and subtractions, including nested constant expressions beneath GEPs. An OR
is treated as addition only when LLVM KnownBits proves that every bit set in
the constant is zero in the other operand. Other arithmetic remains unchanged.
Cast instructions are rewritten at their definitions, preserving dominance
at PHI uses; constant expressions remain constant expressions.

The rule requires an integral pointer address space and equal integer,
pointer and GEP-index widths. It emits a non-inbounds byte GEP. On these
address spaces both forms compute the same base address plus the same offset,
modulo the pointer width. All contributing pointer provenance comes from
the same base. No in-bounds claim, alignment, dereference, memory effect or
ordering is added. Truncated integer addresses, non-integral pointers and
address spaces with shorter GEP indices are left unchanged. LLVM's usual
constant-load folding can then use the original read-only global initializer.
The transform has no function-name or source-opcode cases.

The assembly pilot also uses LLVM's ordinary complete loop unrolling for
compiler-proven constant trip counts of at most 16 and an IR cost threshold
of 100,000. These are compile-time code-size choices, not execution caps or
verifier limits. Unrolling preserves iteration order and all source effects;
unknown counts remain loops. Constant-pointer recovery and O2 follow it,
then exact scalar loop counts are expressed again for any remaining loops.
No bytecode rewrite, scratch map, native replacement or larger stack is used.

Host tests cover nested read-only constants, aligned OR, positive and negative
offsets, modular wraparound, PHI uses and the rejected pointer forms. Kernel
execution and the unavailable AVX512 native oracle are recorded separately
in the assembly workstream's [status](../../../experiments/p-asm-files/STATUS.md).

The same pass bounds direct complete scalar-field accesses in an actual fixed global
array of records. All member indices are constant, and the complete field
lies inside one row. An `inbounds` GEP or a nonwrapping signed row scale
establishes that every defined access has an index inside the allocation;
remainder by its actual extent preserves that index. The original load,
store, metadata, alignment and ordering stay in place. Integer and integral
pointer fields qualify at their complete storage width, including an existing
integer representation of pointer bits. Loaded/stored values keep their
original types and verifier obligations. Atomic accesses, partial fields,
dynamic subfields, escaping addresses and per-CPU storage stay excluded;
the bound adds no pointer or write authority.
[Record-array control/CSV](../../../experiments/v-verifier/RECORD-ARRAY-BOUNDS-20261010.md).
[Complete fields/CSVs](../../../experiments/v-verifier/RECORD-FIELD-BOUNDS-20261011.md)
retain the scoped callback-field bound repair and separate KVM comparison;
containing WK credit remains pending.

Scalarized integer records may instead use one row address followed by
constant byte offsets, or combine the row and constant member indices in one
GEP. For the combined form, recover exactly one variable row term with its
actual element stride and a nonnegative displacement inside that row.
Follow every use to complete integer loads/stores
inside that row; reject escapes, variable or crossing offsets and
pointer/float payloads. The actual initialized global extent and nonwrapping
row scale establish the same index domain. Complete scalar-cell atomic RMWs
also establish that domain. Preserve each access's original width, alignment,
volatility, atomic ordering and operands; refine only its row index. This
adds no kernel-object write contract or pointer authority. Per-CPU globals
remain excluded. [Scalarized rows/CSV](../../../experiments/v-verifier/SCALARIZED-ARRAY-ROWS-20261010.md)
records an IDT bound repair with a remaining input-extent rejection; WK
admission credit remains pending.
[Combined member indices/CSVs](../../../experiments/v-verifier/COMBINED-RECORD-INDICES-20261010.md)
records the NTP array repair, containing WK gains and separate KVM comparison.

An array-typed GEP can also address the prefix of an initialized global
record. For direct complete integer reads, derive the valid index count from
the entire actual allocation, the positive index stride, fixed displacement
and load width. A later index may reach a valid scalar in the record's tail;
the declared prefix-array length must not redirect that read. Single-element
integer wrappers qualify only when their allocation size equals the read
width. Require an `inbounds` address or a nonwrapping signed scale and offset.
Complete integer atomic RMWs also establish this domain; preserve their
operation, operands, volatility, width, alignment and ordering. For a field
after the allocation's prefix, require an already nonnegative index range:
negative indices could otherwise reach valid earlier fields. Ordinary stores,
pointer reads, partial accesses, atomic loads, escaping addresses and per-CPU
storage remain excluded. Preserve each original access. [Allocation bounds and CSVs](../../../experiments/v-verifier/GLOBAL-RECORD-ALLOCATION-20261011.md)
retain the scoped `has_managed_zone` check; WK credit remains pending.
[Atomic fields and CSVs](../../../experiments/v-verifier/GLOBAL-RECORD-ATOMICS-20261011.md)
retain the scoped `x86_del_exclusive` check and separate KVM comparison.

For a fixed stack array, even a bounded variable index can become a prohibited
pointer OR during BPF instruction selection. The late ABI pass reuses finite
array dispatch for nonvolatile integer reads: each branch executes the
original load at its constant source address. It does not read other cells
speculatively or move the array. Actual static allocations, full scalar fields
and the existing modular-address/32-row checks are required; dynamic arrays,
partial views, pointer loads and atomic/volatile reads remain unchanged.
[Regression control/CSV](../../../experiments/v-verifier/STACK-ARRAY-REGRESSION-20261010.md).

An integer-cell array base may be a PHI/select of initialized globals before
its GEP, in either array or scalar-cell spelling. All incoming actual layouts
must be identical integer arrays; unknown, NULL, cyclic, offset, unequal,
pointer-array and per-CPU bases supply no extent. Keep the base choice and
source accesses; the existing nonwrapping/full-cell argument then bounds only
the index. Choosing the smallest allocation would change defined accesses in
a larger incoming array. [Selected allocations/CSVs](../../../experiments/v-verifier/SELECTED-ALLOCATIONS-20261011.md)
records one scoped stock admission and matching separate KVM execution;
containing WK credit remains pending.
