# p-second-hop-20261002.tar.gz

Recorded 2026-10-10 from `results/p-second-hop-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 258,048 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/import-layout/second-hop.md](../../../docs/history/retired-experiments/p-planner/import-layout/second-hop.md):

> This extends the bounded static layout audit by one level. A missing layout
> does not imply a type mismatch, and a matching printed layout establishes
> neither pointer provenance nor lifetime nor callable admission. Inexact and
> transitive accesses remain unresolved. `contract.yaml` and its four cuts were
> not changed. No guest execution or verifier admission is claimed.
>
> Raw target statuses and paired `pahole` output are under
> `results/p-second-hop-20261002/raw/`; the short console summary is
> `results/p-second-hop-20261002-run.log`. Reproduce with:
>
> ```sh
> python3 tools/componentizer/plan/import_second_hop_compare.py \
>   --nested-report results/p-nested-layout-20261002/raw/import-types/layouts/nested-layout-checks.tsv \
>   --build results/p-planner-20261001/build \
>   --out results/p-second-hop-20261002/raw
> ```

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-second-hop-20261002/raw/dumps/drivers_block_brd.c__block_bio.c__bio_endio__bio__block_device__request_queue.consumer.txt`: struct timer_list          timeout;              /*   376    40 */
- `p-second-hop-20261002/raw/dumps/drivers_block_brd.c__block_bio.c__bio_endio__bio__block_device__request_queue.provider.txt`: struct timer_list          timeout;              /*   376    40 */
- `p-second-hop-20261002/raw/second-hop-checks.tsv`: rows=297
- `p-second-hop-20261002/raw/counts.tsv`: rows=4
- `p-second-hop-20261002.tar.gz:artifact-counts`: regular_files=690
- `p-second-hop-20261002.tar.gz:artifact-counts`: member_bytes=1567499

The extract contains 2,419 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 690 regular files and read 691 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- p-second-hop-20261002/raw/second-hop-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-second-hop-20261002/raw/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-second-hop-20261002.tar.gz.001.csv](p-second-hop-20261002.tar.gz.001.csv).
