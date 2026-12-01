# docs-cleanup-robust-futex-pending-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-robust-futex-pending-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/process-versions/robust-futex-pending/README.md](../../../experiments/proto/archive/process-versions/robust-futex-pending/README.md):

> **Evidence:** completed analysis/logs; failed analysis/logs/pre-fix source. Failed record 26 stack notice removed only from parsing view; completed run needs none. Raw/runner summaries unchanged, logs compressed. Image read in place; executable/initramfs removed; no batch.
>
> Full report/reproduction. Audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: in the linked/stale case, while still checking both final words. The failed
- `original-report.md`: [failed run, analysis and compressed pre-fix source](../../../results/px1-robust-futex-pending-20261010a/).
- `original-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `current-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `original-report.md`: **Result:** the corrected run completed all 36 cases, reaped 72 normally exited
- `current-report.md`: **Evidence:** [completed analysis/logs](../../../results/px1-robust-futex-pending-20261010b/); [failed analysis/logs/pre-fix source](../../../results/px1-robust-futex-pending-20261010a/). Failed record 26 stack notice removed only from parsing view; completed run needs none. Raw/runner summaries unchanged, logs compressed. Image read in place; executable/initramfs removed; no batch.
- `docs-cleanup-robust-futex-pending-20261010.tar.gz:artifact-counts`: regular_files=6
- `docs-cleanup-robust-futex-pending-20261010.tar.gz:artifact-counts`: member_bytes=22424

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-robust-futex-pending-20261010.tar.gz.001.csv](docs-cleanup-robust-futex-pending-20261010.tar.gz.001.csv).
