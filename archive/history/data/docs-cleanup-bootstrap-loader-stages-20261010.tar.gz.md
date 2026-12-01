# docs-cleanup-bootstrap-loader-stages-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-bootstrap-loader-stages-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/bootstrap-loader-stages/README.md](../../../experiments/proto/archive/native-abi/bootstrap-loader-stages/README.md):

> Passing logs/config/commands/summary;
> descriptor fault/first build.
> Source differences captured at build start (`-01` present, `-02` none);
> `loglevel=6` hid the first informational line; runner uses 7.
> Compressed records total about 5.7 MiB. Both images built/read in
> `.build/px3-bootstrap-loader-20261010-01/`; no canonical image/IR/BTF copy.
> Full reproduction/options.
> Descriptor lesson;
> clock lesson.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: three-instruction bad-pointer component was rejected with `-EACCES` at every
- `original-report.md`: verifier path selects the stock x86 JIT. Only successfully admitted code is
- `original-report.md`: Result: all five direct admissions passed in KVM. Each processed two BPF
- `current-report.md`: [Passing logs/config/commands/summary](../../../results/px3-bootstrap-loader-20261010-02/);
- `docs-cleanup-bootstrap-loader-stages-20261010.tar.gz:artifact-counts`: regular_files=4
- `docs-cleanup-bootstrap-loader-stages-20261010.tar.gz:artifact-counts`: member_bytes=8957

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-bootstrap-loader-stages-20261010.tar.gz.001.csv](docs-cleanup-bootstrap-loader-stages-20261010.tar.gz.001.csv).
