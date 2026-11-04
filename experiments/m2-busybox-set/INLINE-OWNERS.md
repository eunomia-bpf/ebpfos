# Known inlined function owners

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Read-only LLVM18 analysis of the original minimal BusyBox linked IR (`20261006-2d3e88d9f`). No code generation, execution or admission claim.

| Quantity | Count |
| --- | ---: |
| Defined containing functions | 20,965 |
| Non-debug IR instructions | 968,139 |
| Instructions with an inline location chain | 504,448 |
| Instructions without a debug location | 57,392 |
| Inline source scope records | 38,749 |
| Known source / containing-function pairs | 122,538 |
| Containing functions / source groups | 14,318 / 934 |
| Source scopes in multiple functions / groups | 17,156 / 2,567 |
| Source scopes without a same-metadata standalone definition | 36,020 |
| Repeated display names | 2,707 |
| Unnamed inline scope occurrences | 0 |
| Instructions whose outer scope differs from the containing definition | 0 |
| Unmapped containing functions | 0 |

The pass visits every non-debug instruction and every level of its `DILocation::getInlinedAt()` chain. A containing function is counted once per source scope; an instruction is counted once for that source even when recursive inline scopes repeat. Depth ranges retain the recursion. Nested source scopes all belong to the final containing LLVM function.

Identity is a distinct DISubprogram record, with file, line, compilation unit and optional linkage name preserved. Equal display names are not merged. A standalone definition is associated only by the same metadata record, never by an unqualified name match. Cloned or duplicated metadata may split one logical source function across rows. These rows must be resolved with compiler lineage before an update; neither a name nor a metadata record defines an ELF admission identity.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/m2-inline-owners-20261007.tar.gz (record)](../../archive/history/data/m2-inline-owners-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#inline-owners).
