# U: all-writer pointer facts, 2026-10-10

| Rule | Functions newly admitted | Differential |
| --- | --- | --- |
| C++ image-wide pointer authority and conservative nullability candidates; NULL/initialization/opaque writes included; poison is no pointee proof | Unmeasured; no verifier promotion or WK batch | Existing strict control: checked insertion and canonical reads each 64/64; this step is host analysis only |

The [compiler tool](../../../tools/componentizer/idioms/effect_field_writes.cpp)
adds optional pointer-authority and nullability outputs without changing the
existing scalar output or source IR. All source functions are visited once;
unknown aliases/partial/bulk/assembly writers conservatively taint candidates.
Even a source non-null candidate remains `effective_nullable=1` pending L1's
all-writer and construction/publication checks. Nonzero poison addresses are
not pointer proofs. This is generic compiler accounting, not a completed
memory-model implementation or an unchecked annotation.

[Small key data](pointer-field-facts-20261010.csv): nine safety controls pass
(second NULL writer, poison, unknown alias, partial write, memset, assembly,
initializer, external initialization, and sole non-null candidate), deterministic and unchanged source
IR. Existing 25 scalar controls still pass. On canonical original IR in place,
**20,965 functions / 65,590 memory write sites**, **2,824 resolved pointer-field
slots**, **103,187 conservative unknown-writer/initializer events**, zero
read promotions. That last count includes opaque calls and unresolved mutable
globals, not 103,187 distinct functions or verifier failures. Analysis takes
15.86 seconds, 1,372,140 KiB peak RSS. No function compilation/loading batch
was launched; WK alone measures admission. Lowered whole-image input must
replace opaque assembly before inferring stronger facts.

Canonical `list_sort` has a resolved **NULL store to `list_head.next`**.
The field's resolved writes alone therefore defeat a blanket non-null list
annotation, even without opaque writers (next: 278 stores, two NULL events
including one initializer; prev: 272 stores, one NULL initializer). This is
original source behavior, not an invalid-bytecode crash. Decision: retain
nullable facts; distinguish verified construction/publication and any exclusive
mutation phase before stronger facts can be used. No source store is removed,
and no non-null annotation is accepted without checking that NULL writer.

The strict-control message extractor is also corrected: the hlist add's actual
failure is `R4 pointer arithmetic on ptr_or_null_ prohibited, null-check it first`.
An earlier nonfatal global-BTF diagnostic in the same log was wrongly selected.
Counts and admission verdicts are unchanged; [corrected control CSV](typed-store-nullable-destination-20261010.csv).

Raw: `results/u-nullable-store-20261010/field-fact-checks/`,
`scalar-compat-checks/`, `image-{pointer-authority,nullability,scalar-authority,write-sites}.tsv`,
`image-facts.log`, `image-facts-identity.json` and build logs, alongside the
[separate KVM control](typed-store-nullable-destination-20261010.md).
No canonical IR/BTF/image is copied. Raw remains until both analyses and all
extracts are pushed; then it is compressed. Next: shared L1 facts and checked
object construction/publication, without source guards or per-function
exceptions. No operator wait.

Retention: the KVM and host evidence share the byte-verified
`results/u-nullable-store-20261010.tar.gz` archive (252 files, 8,445,511 bytes).
[Inventory/hashes](typed-store-nullable-retention-20261010.csv). Both analyses
and key CSVs are published before loose raw retirement; no canonical input is
copied or removed.
