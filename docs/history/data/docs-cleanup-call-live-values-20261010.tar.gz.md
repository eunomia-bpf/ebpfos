# docs-cleanup-call-live-values-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-call-live-values-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/call-live-values/README.md](../../../experiments/proto/call-live-values/README.md):

> Passing raw compiler/stack/JIT diagnostics, KVM logs and timing samples
> (about 1.8 MiB); initial setup failure.
> Canonical inputs read in place.
> Full record and command.
> Spill lesson;
> global-layout lesson.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: observable field, then mixes every input into that result. Inputs must remain
- `original-report.md`: pass. This measures a boundary where the caller lacks the callee's effects.
- `original-report.md`: **Result (2026-10-10).**
- `current-report.md`: with an observable field write, then mix inputs into the result. Caller sees
- `current-report.md`: another optimization pass.
- `current-report.md`: | Rule | Functions newly admitted | Differential test |

The extract contains 17 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-call-live-values-20261010.tar.gz.001.csv](docs-cleanup-call-live-values-20261010.tar.gz.001.csv).
