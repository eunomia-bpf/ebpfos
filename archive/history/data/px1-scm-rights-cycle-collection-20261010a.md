# px1-scm-rights-cycle-collection-20261010a

Recorded 2026-10-10 from `results/px1-scm-rights-cycle-collection-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/process-versions/scm-rights-cycle-collection/README.md](../../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/README.md):

> Analysis, 32-row CSV,
> failed-build CSV,
> lesson.
> Raw: `results/px1-scm-rights-cycle-collection-20261010b/`
> and the failed host build,
> retained compressed and untracked. Existing image read in place; temporary
> builds removed. No whole-image batch ran.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `px1-scm-rights-cycle-collection-20261010a/build.log.gz`: /workspaces/repository/experiments/proto/archive/process-versions/scm-rights-cycle-collection/client.cpp:32:17: error: ‘unsigned int poll_events(int)’ defined but not used [-Werror=unused-function]
- `px1-scm-rights-cycle-collection-20261010a:artifact-counts`: regular_files=1
- `px1-scm-rights-cycle-collection-20261010a:artifact-counts`: member_bytes=268

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-scm-rights-cycle-collection-20261010a.001.csv](px1-scm-rights-cycle-collection-20261010a.001.csv).
