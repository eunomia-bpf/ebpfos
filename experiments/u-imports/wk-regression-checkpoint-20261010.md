# U checkpoint — current regressions and blocked rules

| Rule / outstanding check | Functions newly admitted | Differential test |
| --- | --- | --- |
| Original fourteen U loop/store repairs | **No new delta.** Latest completed WK retains twelve named-body admissions; `init_cea_offsets` and `nr_processes` reject for unbounded map offsets. Active WK compiles all fourteen; load verdicts pending. | Earlier regression effects retained; no new execution. |
| Existing RETURNADDR lowering with matching image descriptors | **No new delta.** Completed WK has 104 opcode-22 failures; active compilation has 107. Core `stop_one_cpu`, `__kmalloc_cache_noprof`, `__kmalloc_cache_node_noprof` still stop there. Frozen canonical BTF lacks their descriptors. | Existing frame control only; no source-PC differential or new run. |
| Typed memory / original per-CPU layout | **Held.** Candidate admits a NULL-store/reload write destination; never executed. No compiler binding or kernel rule lands pending operator decision. | Real LRU **64/64** topology/effect matches separate original native IR; that positive does not resolve the destination counterexample. |

[31-row CSV](wk-regression-checkpoint-20261010.csv) reads only WK saved rows,
not a new batch. The original fourteen names come from
`results/u-regressions-20261009.tar.gz`, `u-regressions-20261009/summary.json`.
Verdicts and source hashes are from completed `035509Z/per-function.jsonl.gz`;
active `073245Z/compile-checkpoint.jsonl.gz` supplies compilation only.
The two current rejections are `math between map_value pointer and register
with unbounded min value is not allowed`; they already appear in the
[001808 loss ledger](wk-001808-losses.csv), rather than a new recurrence of
infinite-loop/store rejection.

[Two saved-IR observations](wk-percpu-regression-addresses-20261010.csv)
identify the address in both remaining bodies: `__per_cpu_offset[cpu] +
template_address`. All eight offset-table slots already have constant loads;
their scalar CPU-area delta then feeds pointer arithmetic for `_cea_offset`
(write) or `process_counts` (read). This identifies missing per-CPU address
provenance in the saved emission, not another numeric CPU-index fix. Admission
under the original Linux layout still needs the held typed-memory model;
neither capping the delta nor restoring instance arrays supplies that model.
The unit hashes in this extract hash decompressed saved bitcode, distinct from
WK's prepared input hashes. Active load verdicts remain pending.

The existing frame lowering and descriptors are already implemented; recompiling
against the same frozen image does not add the missing BTF binding. WK owns
image selection and the next full run. No independent full run, compiler probe,
KVM guest, new results directory or raw deletion occurred in this checkpoint.
[Memory-model decision boundary](../../docs/idioms/memory-model.md),
[decisive control and CSVs](typed-store-source-views-20261010.md).
