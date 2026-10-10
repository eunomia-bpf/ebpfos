# docs-cleanup-futex-requeue-bitset-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-futex-requeue-bitset-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/futex-requeue-bitset/README.md](../../../experiments/proto/futex-requeue-bitset/README.md):

> Compressed raw logs, commands and checked analysis.
> Two input-device notices split record 4; watchdog splits record 27.
> `analysis.json` records exact removal only from parsing view and checks all
> 32 complete records; raw/runner's partial summary unchanged. Results untracked;
> image read in place; temporary executable/initramfs removed; no batch.
> Full report/reproduction.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: Every reference rejected mask 4 and selected waiter 2 then waiter 1. After the
- `original-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `current-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `original-report.md`: **Result:** all 32 cases passed, 128 waiter threads joined, final wakes found
- `current-report.md`: **Result:** 32 cases pass; 128 waiter threads joined; final wakes find zero
- `current-report.md`: Guest uses `kvm-clock`; remote-CPU clocksource watchdog timeout retained.
- `current-report.md`: 32 complete records; raw/runner's partial summary unchanged. Results untracked;

The extract contains 20 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-futex-requeue-bitset-20261010.tar.gz.001.csv](docs-cleanup-futex-requeue-bitset-20261010.tar.gz.001.csv).
