# docs-cleanup-untrusted-btf-faults-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-untrusted-btf-faults-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/untrusted-btf-faults/README.md](../../../experiments/proto/archive/native-abi/untrusted-btf-faults/README.md):

> Raw: `results/px3-untrusted-btf-faults-20261010-02/` contains compressed
> serial, native diagnostics, verifier logs, object and admitted machine bytes,
> plus `summary.json` and commands. The failed NULL control is retained under
> `results/px3-untrusted-btf-faults-20261010-01/`.
> The committed CSV extract retains both runs' admission
> verdicts, component sizes, final native and compiled values, and completion
> counts; run 01 is explicitly marked as an incomplete native oops.
>
>
> Full report/reproduction. Cleanup audit; CSV.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: plus `summary.json` and commands. The failed NULL control is retained under
- `current-report.md`: plus `summary.json` and commands. The failed NULL control is retained under
- `original-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `current-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `original-report.md`: Question: does an admitted typed field read preserve an exception load's
- `cleanup-counts.csv`: rows=5
- `docs-cleanup-untrusted-btf-faults-20261010.tar.gz:artifact-counts`: regular_files=7
- `docs-cleanup-untrusted-btf-faults-20261010.tar.gz:artifact-counts`: member_bytes=23038

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [docs-cleanup-untrusted-btf-faults-20261010.tar.gz.001.csv](docs-cleanup-untrusted-btf-faults-20261010.tar.gz.001.csv).
