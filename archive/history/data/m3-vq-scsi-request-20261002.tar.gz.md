# m3-vq-scsi-request-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-vq-scsi-request-20261002.tar.gz`. Run date 2026-10-02 (name); workstream M3; stored allocation 487,424 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/next-callback-boundaries.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/next-callback-boundaries.md):

> Raw extracted bitcode, `llvm-nm` output and the IRQ import-filter reports
> are in `results/m3-vq-scsi-request-20261002/`. The filter reports 11
> unresolved symbols for the linked request source closure and 14 for the
> console input source closure; these include compiler string symbols and
> unbound generic operations, so these counts are only first-failure
> diagnostics, not final BPF import counts. Neither closure was loaded in KVM.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m3-vq-scsi-request-20261002/console-filter.tsv`: counts.status.rejected=14
- `m3-vq-scsi-request-20261002/console-filter.tsv`: small_rows[0].status=rejected
- `m3-vq-scsi-request-20261002/console-filter.tsv`: small_rows[1].status=rejected
- `m3-vq-scsi-request-20261002/console-filter.tsv`: small_rows[2].status=rejected
- `m3-vq-scsi-request-20261002/console-filter.tsv`: small_rows[3].status=rejected
- `m3-vq-scsi-request-20261002/console-filter.tsv`: small_rows[4].status=rejected
- `m3-vq-scsi-request-20261002/request-filter.tsv`: small_rows[5].status=rejected
- `m3-vq-scsi-request-20261002/request-filter.tsv`: small_rows[6].status=rejected
- `m3-vq-scsi-request-20261002/request-filter.tsv`: small_rows[7].status=rejected
- `m3-vq-scsi-request-20261002/request-filter.tsv`: small_rows[8].status=rejected
- `m3-vq-scsi-request-20261002/request-filter.tsv`: small_rows[9].status=rejected
- `m3-vq-scsi-request-20261002/request-filter.tsv`: small_rows[10].status=rejected

The extract contains 101 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 10 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [m3-vq-scsi-request-20261002.tar.gz.key-001.csv](m3-vq-scsi-request-20261002.tar.gz.key-001.csv).
