# Immutable table bounds lost through quotient arithmetic

An immutable lookup table can still fail stock bounds reasoning when its source index comes from quotient/remainder arithmetic. A compiler selection limit is another independent barrier.

## What happened

On 2026-10-10 [d4b63db0](https://github.com/eunomia-bpf/ebpfos/commit/d4b63db0) committed the idiom owner’s finding:

WK `212020` rejected both decimal helpers at `decpair` loads: verifier scalar
bounds did not retain the quotient/remainder relation. A 100-cell `u16` table
also exceeded the compiler's former 32-entry folding limit.
Packing logical cells into 64-bit constants keeps 32 selectable words, without
new memory contracts; source values and modular addresses remain unchanged.
Evidence: `results/v-packed-tables-20261010.tar.gz`; rule and limits:
[immutable integer tables](../history/idioms/constant-tables.md). Full WK gain is pending.

The [packed-result repair/CSVs](../../experiments/v-verifier/PACKED-CELL-BOUNDS-20261010.md)
finds another loss after packing: the shifted byte is bounded by 255 even
though every actual opcode index is at most 130. Folding the incoming table
PHI alone still rejects `acpi_ps_get_opcode_name` on `off=6120`, with the
3,144-byte record allocation. An identity remainder by the actual unsigned
maximum plus one exposes the invariant: the same body independently admits
on canonical stock KVM (963 processed instructions). Its argument-reader
counterpart still exceeds the 8,193-jump limit; no admission is credited there.
The generic mutable-payload control matches 8,192 separate native/eBPF pairs;
the containing WK delta remains pending. Raw:
`results/v-packed-cell-bounds-20261010.tar.gz`.

## Root cause

Inference: the verifier did not retain the scalar quotient/remainder relation needed for decpair bounds; the compiler separately limited table folding to thirty-two selections.

Packing introduced a second loss: shifting a word and truncating to a byte
exposes the storage width, but not the finite initializer's smaller maximum.
The two ACPI address inputs also arrived through a PHI rather than a select.
The [2026-10-10 compiler change](https://github.com/eunomia-bpf/ebpfos/commit/d06a1fb36b7a75a72b9dba5b56c40bf58959c522)
addresses both independently; the retained PHI-only rejection demonstrates
why resolving storage choice alone did not establish the subsequent index bound.

## Options and trade-offs

Adding an assumed range or trusted memory would not establish source semantics. Packing narrow logical cells into full-width constants preserves values/addresses for the supported immutable table with more selection logic and compiler effort. It avoids new memory contracts and keeps stock verification unchanged, fitting P2/P3/P4. A larger table may still need another faithful representation; per-function stock/differential success is separate from pending full WK gain or performance.

Inference from the [scoped comparisons](../../experiments/v-verifier/PACKED-CELL-BOUNDS-20261010.md):
retaining the packed shift is compact but leaves this result bounded only by
255. Using the actual immutable unsigned maximum plus one as an identity
remainder exposes a stronger invariant without changing any defined result,
including fallback workstreams. Zero folds to zero and a full-width maximum adds
no remainder; this avoids a wrapped zero divisor. It requires initializer
analysis and additional scalar instructions. The named ACPI body grows from
26 to 252 root slots and from 24 to 963 processed verifier instructions;
runtime cost is unmeasured. These are costs of this complete lowering,
not the isolated price of the remainder.

Expanding PHIs with predecessor-local computations or arbitrary incoming
counts would require more control-flow reasoning. The chosen two-constant
case carries the original edge choice in a Boolean PHI, keeps indices at the
original load and folds both reads completely, avoiding speculative access
to an unselected allocation. Mutable `kmalloc_size_roundup` storage cannot
use its initialization-time values as permanent bounds. Keeping that refusal
preserves Linux behavior, at the cost of an unresolved admission barrier.
The [idiom](../history/idioms/constant-tables.md) retains these exclusions and the
32-word budget; no verifier budget or memory permission changes.

## Decision and rule location

[Immutable table idiom](../history/idioms/constant-tables.md) owns the supported bounds and packing rule; [design Measurement](../../docs/design.md) keeps whole-image gain separate.

## Notice it early

Inspect index ranges at the lookup and the compiler’s logical versus physical entry counts. Test packing, signedness and modular address exclusions.

Inspect both the storage-choice form and the range of the selected value at
its next use. Keep zero, high-bit unsigned maxima, full-width maxima, partial
words and wrapped addresses in the [host controls](../../tools/componentizer/idioms/test_constant_table_loads.py).
Keep unknown/mutable arms and predecessor-local or larger PHIs in the
[choice refusals](../../tools/componentizer/idioms/test_selected_constant_tables.py).
Record the next rejection after a bound repair: `acpi_ps_get_arg` still
exceeds the stock jump limit, so clearing its map failure supplies no gain.

## Related lessons

[nested table modular addresses](nested-table-modular-addresses.md), [loop scalar range](loop-scalar-range.md), [source less admissions](source-less-admissions.md), [zero gain probes](zero-gain-probes.md).

[Selected constant allocations](selected-constant-table-addresses.md),
[partial stock measurement](partial-stock-cohort-scope.md), and
[performance attribution](performance-attribution.md).
