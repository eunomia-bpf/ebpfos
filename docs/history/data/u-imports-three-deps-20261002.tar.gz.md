# u-imports-three-deps-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-three-deps-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 4,784,128 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The follow-on pass initially reported zero candidates because it looked for
> the original C slices beside the new result table. The scanner now accepts
> `--candidate-slices` for chained passes and fails if that directory is absent.
> Reusing the original same-build slices, the three-dependency pass examined
> 16 parents and 18 provider names; none closed. The remaining candidates end
> at external references, writable native state, or a missing same-build C
> definition. Raw: `results/u-imports-three-deps-20261002/promotions.tsv`.
> The reconciled coverage and KVM results above are unchanged.

From [docs/lessons/missing-candidate-slice-directory.md](../../../docs/lessons/missing-candidate-slice-directory.md):

> On 2026-10-02 9ccdc01f repaired U's follow-on recursive closure scanner. The complete recursive-leaf record says it initially reported zero candidates because it looked for original C slices beside the newly generated result table. The scanner gained an explicit `--candidate-slices` input and failed if that directory was absent. Reusing the original same-build slices, the three-dependency pass examined 16 parents and 18 provider names; none closed because of real external references, writable state or missing source definitions. Raw: `results/u-imports-three-deps-20261002/promotions.tsv`. This was host analysis; no new KVM admission or execution occurred, and the reconciled earlier coverage remained unchanged.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 62 regular files and read 32 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-imports-three-deps-20261002/closed-leaves.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-three-deps-20261002/promotions.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [u-imports-three-deps-20261002.tar.gz.key-001.csv](u-imports-three-deps-20261002.tar.gz.key-001.csv).
