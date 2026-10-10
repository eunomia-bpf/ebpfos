# p-second-hop-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-second-hop-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 258,048 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/import-layout/second-hop.md](../../../docs/history/retired-experiments/p-planner/import-layout/second-hop.md):

> Raw target statuses and paired `pahole` output are under
> `results/p-second-hop-20261002/raw/`; the short console summary is
> `results/p-second-hop-20261002-run.log`. Reproduce with:

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-second-hop-20261002/raw/dumps/drivers_block_brd.c__block_bio.c__bio_endio__bio__block_device__request_queue.consumer.txt`: struct timer_list          timeout;              /*   376    40 */
- `p-second-hop-20261002/raw/dumps/drivers_block_brd.c__block_bio.c__bio_endio__bio__block_device__request_queue.provider.txt`: struct timer_list          timeout;              /*   376    40 */

The extract contains 2,411 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 690 regular files and read 690 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- p-second-hop-20261002/raw/second-hop-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-second-hop-20261002/raw/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-second-hop-20261002.tar.gz.key-001.csv](p-second-hop-20261002.tar.gz.key-001.csv).
