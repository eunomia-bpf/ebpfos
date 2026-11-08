# Typed pointer/tag pair batch

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The MC-generated `AND64ri8` family accepts a typed pointer and scalar flags
that are already separate. It returns the identical pointer and writes the
masked scalar flags to a verifier-checked eight-byte output. Masks 1, 3 and 7
have four vanilla BPF proof instructions and bound x86 bytes. The stock
verifier retains the input pointer state; this operation cannot manufacture a
pointer from an encoded integer. See [interface.md](interface.md).

[cut-rank.tsv](cut-rank.tsv) ranks source mask candidates by **existing cut
source-bearing admissions**, then loader admissions and pointer-bitwise
failures. Inputs are
the matching-image 1,031-root IR, the pinned cut decision table, and the actual
891-object/221-admission load table from
`results/m2-p-div64-merged-20261004/full-load/coverage.tsv`. The decision-table
filename says 222; the raw table has 221 program admissions. The source-presence
join uses the retained `selected891-audited/source-bodies.tsv` snapshot in
`results/q-pointer-tags-20261005/cut-source-bodies.tsv`; its two whole-table
admission differences are outside these ranked candidates. Candidate masks
are not confirmed tag idioms or predicted admissions: a root with a pointer
failure can also contain ordinary flag masks. Root bodies are inventoried;
callee closures are not credited to this table. Shifts and pointer hashes are
excluded from the tag-failure grouping.

Mask-one set candidates include three source-bearing admissions and one probe;
`downgrade_write` has a first pointer-bitwise failure. Mask-one extraction includes one source-bearing admission and one probe,
and first failures in `folio_add_new_anon_rmap` and `next_uptodate_folio`.
Mutex owner candidates use masks three and seven. **No candidate has a retained
SSA pointer with sufficient proven alignment**. An aligned integer storage
slot is not proof of the encoded pointer's alignment, type or lifetime.
The inventory fixture checks this distinction and excludes a pointer hash;
the generator's three tests check MC bytes, native ABI behavior and generated
header/manifest consistency. These are host diagnostics.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/m2-p-div64-merged-20261004/full-load/coverage.tsv`, `results/q-pointer-tags-20261005/cut-source-bodies.tsv`, `results/q-pointer-tags-20261005/primitive-kvm/`, `results/q-pointer-tags-20261005/canonical-reload/`.

[Full technical record and rounds](../../../history/2026-10-10-p-planner-kop-pointer-tags-rounds.md#status).
