# The final GEP did not describe the complete constant-storage address

A load’s last address operation may describe only a cell inside an earlier row or record address. Matching that operation alone loses the original allocation and the full modular offset.

## What happened

On 2026-10-10 [8a3bd107](https://github.com/eunomia-bpf/ebpfos/commit/8a3bd107) found chained row/cell GEPs in base64_encode and dense `{i32,i32}` fields in HUF_selectDecoder. Recovering the full chain and checking actual storage offsets removed nine/four loads; bodies grew 132→1,068 and 27→458 instruction slots. The 32-word scalar-selection limit stayed unchanged. [The host control](../../tools/componentizer/idioms/test_constant_storage_tables.py) covers 1,290 defined addresses, negative constant offsets, wrapped row crossings, eight exclusions, unchanged native IR and idempotence. Corrected HUF execution matched 4,096 separate KVM pairs; whole-image gain remains pending. Evidence: `results/v-type-next-20261010.tar.gz` and [table idiom](../history/idioms/constant-tables.md).

On 2026-10-10 [04ddaef7](https://github.com/eunomia-bpf/ebpfos/commit/04ddaef7) added a distinct [exact scalar-field projection](immutable-record-field-selection.md) for mixed/padded immutable records. This extends supported reads without flattening neighboring fields or padding; the earlier homogeneous-storage restriction still applies to flattening.

On 2026-10-10 `inat_get_xop_attribute` read a `[24 x ptr]` view of actual
`<{ptr,ptr,ptr,[21 x ptr]}>` immutable storage. An array-only pointer matcher
missed this dense layout. Extending the existing storage-offset check to
defined constant data pointers removed the pointer-table read: canonical stock
rejection (`value_size=192 off=2040 size=8`) became independent global admission.
All 32,768 separate native/eBPF KVM pairs matched. The 32-cell limit remains;
WK containing-run gain is pending. [Analysis/CSVs](../../experiments/v-verifier/POINTER-TABLE-STORAGE-20261010.md)
cite `results/v-pointer-table-storage-20261010.tar.gz` and the 102-pair,
18-exclusion host control.

## Root cause

The matcher interpreted one GEP spelling as the allocation description. The load instead needs all constant/scaled offsets rooted in the real immutable global, with DataLayout-checked dense storage.

## Options and trade-offs

Keeping source loads is faithful but leaves their verifier-bound barrier. Summing the complete modular byte address and proving homogeneous cell offsets preserves supported values without runtime checks, at static-analysis and substantial code-size cost. Flattening padding/mixed fields or partial byte reinterpretations would invent contents and remains excluded. P2/P3/P4 require faithful generic lowering; stock verification stays unchanged and independent HUF success supplies neither image gain nor P6 timing.

For dense pointer storage, selecting each existing data address or NULL through
CFG/PHIs preserves the source object identity; replacing pointers with numeric
addresses would require a new, unjustified provenance contract. Keeping the
source load requires less compiler work but retains the observed map-bound
failure. [The C++ repair](https://github.com/eunomia-bpf/ebpfos/commit/68b5979379b9dfc0e1d17a50732c0519dc974dfe)
extends the same offset/layout proof and excludes function addresses,
integer-to-pointer constants and undefined cells. Its selected body grows
33→56 translated slots and stock work changes 17 rejected→91 accepted
instructions; these are code/work costs, with no measured execution-time gain.
The 32,768 matching pairs include all 6,144 valid map/opcode combinations and
invalid selectors; they do not prove arbitrary pointer use or concurrency.
[Measured scope and CSVs](../../experiments/v-verifier/POINTER-TABLE-STORAGE-20261010.md).

## Decision and rule location

[The immutable-table idiom](../history/idioms/constant-tables.md) and [C++ pass](../../tools/componentizer/idioms/constant_table_loads.cpp) own supported storage/offset limits. [Design Measurement](../../docs/design.md) owns image-gain accounting.

## Notice it early

Test row and cell addresses formed in separate instructions, negative/wrapped offsets, dense records and padding exclusions. Compare actual allocation offsets rather than final GEP syntax.
For pointer cells, compare actual selected object addresses and NULL results;
test packed records whose source array view differs from the definition.
[Retained host controls](../../tools/componentizer/idioms/test_constant_pointer_storage.py)
cover the dense-pointer repair and its exclusions.

## Related lessons

[nested table modular addresses](nested-table-modular-addresses.md), [exact immutable fields](immutable-record-field-selection.md), [array member bounds versus allocation](array-member-bounds-versus-allocation.md), [target triple before specific pass](target-triple-before-specific-pass.md).

## Unsized views and repeated flag predicates

Evidence owner: [3061e803](https://github.com/eunomia-bpf/ebpfos/commit/3061e803). The separate [immutable record predicate lesson](immutable-record-sentinel-predicates.md) owns the combined sentinel/outlining route; this section records actual-allocation recovery and predicate projection, without assigning them separate admission gains.

The 2026-10-10 ACPI regression used `_ctype` through a `[0 x i8]` GEP even though the linked global supplied all 256 bytes. Requiring the GEP spelling to equal the allocation type missed those reads. Recovering its actual modular byte offset permits the existing dense-storage checks to apply. Projecting sole masked zero/nonzero uses packs exact Boolean values into four words; scalar word masks remove the repeated word-selection branches. A compact intermediate body still exceeded the stock 8,193-jump sequence limit, and mask selection alone then reached the instruction limit. Those are compiler/verifier observations, not admission gains. The final nested-predicate repair and 1,802 host comparisons are recorded in [the short report and CSV](../../experiments/v-verifier/ACPI-REGRESSION-20261010.md), raw `results/v-acpi-regression-20261010.tar.gz`.

The 2026-10-10 selected-table check, [59f9448a](https://github.com/eunomia-bpf/ebpfos/commit/59f9448a), found a stale test excluding a `[4 x i64]`
view of a real three-word allocation. Both the pre-change compiler and the
new compiler already fold it by its actual byte offset; the new selection
rule did not change that verdict. The corrected test compares all three
defined cells and modular aliases against native IR and counts 39 ordinary
host comparisons. [Evidence/CSV](../../experiments/v-verifier/SELECTED-TABLES-20261010.md)
retain the old failed expectation and the prior-compiler control alongside
the final passing suite; an invalid fourth source cell is never executed.

Requiring the view's declared length to match the allocation would reject defined byte addresses and contradict the existing actual-storage rule. Correcting the test to compare only real cells preserves the source contract with small host-test effort; neither the old failed expectation nor its correction measures stock gain. This recurrence is the same allocation-versus-view trap, separate from the new [two-address selection](selected-constant-table-addresses.md).

## Dense nested pointer storage, 2026-10-14

The [AVX lookup check/CSV](../../experiments/v-verifier/COMPOUND-BOUNDS-20261014.md) finds a `[32 x [4 x ptr]]` view backed by packed `<{[8 x [4 x ptr]], [24 x [4 x ptr]]}>` initialized storage. The array matcher already allows 128 pointer cells; the equivalent dense-storage matcher stopped at 32. Reuse its exact field-offset/extent proof and existing equal-cell CFG sharing with the same 128-cell limit. Four host exclusions retain padding, mutable storage, volatile reads and excessive capacity. A diagnostic omitting this production pass admitted but differed in 170/4,096 results while libbpf skipped readonly pointer relocations; the corrected pass eliminates both table loads and matches all 4,096 native pairs. Failed and passing raw recipes remain in `results/v-compound-bounds-20261014/`.
