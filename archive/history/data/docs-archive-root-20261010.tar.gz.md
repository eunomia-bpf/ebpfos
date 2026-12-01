# docs-archive-root-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-archive-root-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/lessons/archive-relocation.md](../../lessons/retained-archive-layout.md#archive-relocation):

> Fixed-depth parent lookups point into `docs/history/` after relocation; aliases do not help when a runner resolves its path or changes to its physical directory.
> Retained runners now locate the repository by `CONTRIBUTING.md` / git; canonical inputs and original commands remain at their existing paths.
> Evidence: `results/docs-archive-root-20261010.tar.gz` (six old/new-path controls; no census or KVM run); relocation rule: `CONTRIBUTING.md`, Git workflow.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `docs-archive-root-20261010/root-resolution.json`: checks[0].pass=true
- `docs-archive-root-20261010/root-resolution.json`: checks[1].pass=true
- `docs-archive-root-20261010/root-resolution.json`: checks[2].pass=true
- `docs-archive-root-20261010/root-resolution.json`: checks[5].pass=true
- `docs-archive-root-20261010.tar.gz:artifact-counts`: regular_files=1
- `docs-archive-root-20261010.tar.gz:artifact-counts`: member_bytes=1004

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-archive-root-20261010.tar.gz.001.csv](docs-archive-root-20261010.tar.gz.001.csv).
