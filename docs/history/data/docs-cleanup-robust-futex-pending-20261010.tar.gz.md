# docs-cleanup-robust-futex-pending-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-robust-futex-pending-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/robust-futex-pending/README.md](../../../experiments/proto/robust-futex-pending/README.md):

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
- `current-report.md`: **Probe error:** first run stopped after 27 complete cases: compared earlier read with final post-reap word; failing read unprinted. Corrected probe allows both valid linked/stale intermediate reads and checks final words. Failed logs/pre-fix source retained; not Linux failure or completed 36-case run.
- `current-report.md`: Setup medians, us: unlinked stale/rebound/cleared 8.16/4.49/3.21; linked stale/rebound 2.64/3.72. Range 2.55–473.89 includes copy/list/pending stores, requeue, empty-source wake check/clocks. Requeue 1.87–472.05 us; natural candidate/reference returns 0.044–12.947/0.040–6.048 ms from pre-exit timestamp; quiet windows 5.16–12.95 ms; manual-wake return 39.52–215.11 us. Outliers retained; both kvm-clock guests reported remote-CPU watchdog timeout. No bounds.
- `current-report.md`: **Evidence:** [completed analysis/logs](../../../results/px1-robust-futex-pending-20261010b/); [failed analysis/logs/pre-fix source](../../../results/px1-robust-futex-pending-20261010a/). Failed record 26 stack notice removed only from parsing view; completed run needs none. Raw/runner summaries unchanged, logs compressed. Image read in place; executable/initramfs removed; no batch.

The extract contains 21 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-robust-futex-pending-20261010.tar.gz.001.csv](docs-cleanup-robust-futex-pending-20261010.tar.gz.001.csv).
