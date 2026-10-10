# p-planner-cross-tu-20261002.tar.gz

Recorded 2026-10-10 from `results/p-planner-cross-tu-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 1,753,088 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-rounds.md](../../../docs/history/2026-10-10-p-planner-rounds.md):

> Raw planner output: `results/p-planner-cross-tu-20261002/combined-plan/` (untracked). The rerun reused the earlier in-Kbuild IR and inventory from `results/p-planner-20261001/`. Machine-readable counts are in `boundary-summary.tsv`; the full per-site proposal is in `contract.yaml` under `combined_cut`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-planner-cross-tu-20261002/btf-generated/composition.tsv`: rows=954
- `p-planner-cross-tu-20261002/btf-generated/btf-entry-checks.tsv`: rows=4
- `p-planner-cross-tu-20261002/btf-generated/btf-entry-checks.tsv`: counts.status.exact_type_ids=2
- `p-planner-cross-tu-20261002/btf-entry-raw.tsv`: rows=4
- `p-planner-cross-tu-20261002.tar.gz:artifact-counts`: regular_files=45
- `p-planner-cross-tu-20261002.tar.gz:artifact-counts`: member_bytes=19831053

The extract contains 33,259 observation/field/table rows from 31 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 45 regular files and read 36 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- p-planner-cross-tu-20261002/btf-generated/composition.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-planner-cross-tu-20261002/btf-generated/service-gaps.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-planner-cross-tu-20261002/combined-plan/service-gap-objects.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-planner-cross-tu-20261002/combined-plan/composition-edges.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-planner-cross-tu-20261002/combined-generated/composition.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-planner-cross-tu-20261002/combined-generated/service-gaps.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-planner-cross-tu-20261002/btf-plan/service-gap-objects.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-planner-cross-tu-20261002/btf-plan/composition-edges.tsv: no unambiguous named header; cells retained by position, column meanings need review

14 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-planner-cross-tu-20261002.tar.gz.001.csv](p-planner-cross-tu-20261002.tar.gz.001.csv), [p-planner-cross-tu-20261002.tar.gz.002.csv](p-planner-cross-tu-20261002.tar.gz.002.csv), [p-planner-cross-tu-20261002.tar.gz.003.csv](p-planner-cross-tu-20261002.tar.gz.003.csv), [p-planner-cross-tu-20261002.tar.gz.004.csv](p-planner-cross-tu-20261002.tar.gz.004.csv), [p-planner-cross-tu-20261002.tar.gz.header-audit.csv](p-planner-cross-tu-20261002.tar.gz.header-audit.csv).
