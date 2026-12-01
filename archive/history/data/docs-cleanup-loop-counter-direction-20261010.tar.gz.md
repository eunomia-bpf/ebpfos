# docs-cleanup-loop-counter-direction-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-loop-counter-direction-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/loops/loop-counter-direction/README.md](../../../experiments/proto/archive/loops/loop-counter-direction/README.md):

> **Raw path:** results/proto-loop-counter-direction-20261010/
> (~2.7 MiB, compressed): sources, IR/objects/disassembly, commands, KVM/verifier logs, translated BPF, native results/summary/audit. After guest completion, a Python
> module-name collision stopped host postprocessing. The import was repaired
> and the saved archive audited without another guest run; the preceding
> width prototype's same import was repaired too;
> trap.
> Canonical image/library used in place; no whole-image compilation or load.
>
>
> Full report/reproduction. Cleanup audit; CSV.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `references.txt`: docs/lessons/px2-prototype-helper-import-shadowing.md:3:An orchestration import can select another workstream's module without a syntax error. The resulting host-report failure must remain separate from already completed guest loads. Explicit helper loading protects the observed report-layout mismatch without changing compiler or verifier behavior. [Control](../../../experiments/proto/archive/loops/loop-counter-direction/README.md).
- `original-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `current-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `original-report.md`: Eight branches select mask, mixed seed and result addition, then make one
- `cleanup-counts.csv`: rows=5
- `docs-cleanup-loop-counter-direction-20261010.tar.gz:artifact-counts`: regular_files=7
- `docs-cleanup-loop-counter-direction-20261010.tar.gz:artifact-counts`: member_bytes=25366

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [docs-cleanup-loop-counter-direction-20261010.tar.gz.001.csv](docs-cleanup-loop-counter-direction-20261010.tar.gz.001.csv).
