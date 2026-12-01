# docs-cleanup-paired-byte-counter-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-paired-byte-counter-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/paired-byte-counter/README.md](../../../experiments/proto/archive/native-abi/paired-byte-counter/README.md):

> **Data/raw:** results.csv, eight rows/3,425 bytes: both
> attempts, proof counts, timings and coverage. Unavailable translated/JIT
> sizes and named checks lost to log saturation are blank.
> results/proto-paired-byte-counter-20261010/:
> ~11.7 MiB compressed inputs, objects, both KVM runs/logs, translated controls
> and comparisons; expanded extractor `extract.py-final.gz`. Evidence retained;
> canonical inputs read in place. No whole-image run.
>
> Full report/reproduction.
> Cleanup audit; CSV.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: input fields unchanged. **All four u8 programs failed** with
- `current-report.md`: input fields unchanged. **All four u8 programs failed** with
- `original-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `current-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `original-report.md`: Eight branches select mask, seed mixing and result addition before one
- `cleanup-counts.csv`: rows=5
- `docs-cleanup-paired-byte-counter-20261010.tar.gz:artifact-counts`: regular_files=7
- `docs-cleanup-paired-byte-counter-20261010.tar.gz:artifact-counts`: member_bytes=25015

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [docs-cleanup-paired-byte-counter-20261010.tar.gz.001.csv](docs-cleanup-paired-byte-counter-20261010.tar.gz.001.csv).
