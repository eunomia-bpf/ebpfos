# Native aggregate storage types, 2026-10-06

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Source commit `7203249b` extends the C++ LLVM/libbpf pass to recover native
aggregate storage roots and pointer-field types through folded LLVM address
expressions. The stock checker and budgets are unchanged. Fresh original loads
remain **784 compiled / 9 accepted**; the frozen matching replay remains
**747 compiled / 20 accepted / 17 clean composed**. **V gain 0.** The remaining
type-class failures require further work.

A native `.ksyms` declaration can describe an array or record rather than a
function-register ABI value. The pass now checks its unique matching native
BTF VAR against the actual LLVM allocated storage: every physical field,
offset, size and array bound must match. Explicit LLVM byte padding may occupy
only gaps between native fields. A union representation must be one full-sized
native alternative; ambiguous pointer-member loads remain untyped.

Available source descriptions must match the same native VAR, including their
fields and qualifiers. Missing debug descriptions, nonempty debug expressions,
unsupported tags, incompatible storage and ambiguous VARs are skipped. Nested
source forward declarations do not prevent recovery when the available graph
and actual storage match. The pass adds no trust, authority or parent extent.

LLVM constant-expression GEPs, full pointer-width casts and constant add/subtract
now propagate the same type/offset facts as instruction addresses. Field loads
still need an exact matching native field within the record or array. Truncation,
unknown scalar roots, variable address expressions and ambiguous union loads
receive no pointer-field fact. No source operations, memory accesses or emitted
objects are rewritten.

The pass reports `global_storage_roots` alongside existing pointer, field and
container facts. This is analysis for later LLVM consumers; descriptive BTF
alone does not change the stock verifier's register provenance.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-btf-native-storage-20261005.tar.gz](../../results/v-btf-native-storage-20261005.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-native-storage).
