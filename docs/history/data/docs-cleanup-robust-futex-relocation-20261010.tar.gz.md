# docs-cleanup-robust-futex-relocation-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-robust-futex-relocation-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/robust-futex-relocation/README.md](../../../experiments/proto/robust-futex-relocation/README.md):

> **Evidence:** logs, identity, commands, analysis. Stack-depth notice split record 25; analysis removes that exact notice only in parsing view, checks complete records; raw/partial summary unchanged. Existing image read in place; executable/initramfs removed. No whole-image batch.
>
> Full report and reproduction. Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `current-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `original-report.md`: **Result:** all 32 diagnostic cases passed. All 64 owners exited normally and
- `original-report.md`: partial summary are unchanged. Results untracked; existing image read in place;
- `current-report.md`: **All 32 cases passed**; 64 owners exited normally/reaped, 64 waiters joined, final wakes found no registrations. H = original held value; D = FUTEX_WAITERS | FUTEX_OWNER_DIED (`0xc0000000`, TID cleared).
- `current-report.md`: **Evidence:** [logs, identity, commands, analysis](../../../results/px1-robust-futex-relocation-20261010a/). Stack-depth notice split record 25; analysis removes that exact notice only in parsing view, checks complete records; raw/partial summary unchanged. Existing image read in place; executable/initramfs removed. No whole-image batch.

The extract contains 16 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-robust-futex-relocation-20261010.tar.gz.001.csv](docs-cleanup-robust-futex-relocation-20261010.tar.gz.001.csv).
