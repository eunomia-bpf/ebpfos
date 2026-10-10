# p-service-btf-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-service-btf-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/effect-classification/service-btf.md](../../../docs/history/retired-experiments/p-planner/effect-classification/service-btf.md):

> The BTF match is only an opaque-pointer ABI check. Static set8 absence is
> evidence against direct built-in kfunc binding of these native names in this
> image; it does not rule out later module registration or a separate generic
> L1 service. No guest verifier or execution result is claimed. Contract
> classification, cut counts and the 337-candidate screen are unchanged.
> Raw per-pair data and image identity are under
> `results/p-service-btf-20261002/`.

From [docs/history/retired-experiments/p-planner/import-callable/service-summary.md](../../../docs/history/retired-experiments/p-planner/import-callable/service-summary.md):

> ```sh
> sh experiments/p-planner/import-callable/run-kvm.sh \
>   results/p-service-callable-20261002 \
>   results/p-kop-20261001/round16-pause/bzImage \
>   results/p-service-btf-20261002/service-btf.tsv
> ```

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- p-service-btf-20261002/mismatch-fixture.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-service-btf-20261002/mismatch-result.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-service-btf-20261002/service-btf.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-service-btf-20261002.tar.gz.key-001.csv](p-service-btf-20261002.tar.gz.key-001.csv).
