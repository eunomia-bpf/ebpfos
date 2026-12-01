# docs-cleanup-loop-counter-width-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-loop-counter-width-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/loops/loop-counter-width/README.md](../../../experiments/proto/archive/loops/loop-counter-width/README.md):

> The runner's shared-helper import was subsequently repaired with the
> direction prototype; it could select
> WK's audit module instead of the local audit. Original sources remain in
> the raw directory; the repaired import was checked against this saved run.
>
> Full report/reproduction. Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: zero; saved errno 22 is retained from libbpf probing, not a failed load.
- `current-report.md`: Four globals report independent recurrence success; no stock limit reached (processed limit 1,000,000). Complete level-one logs: 101 bytes/static, 169/global. Load return zero; saved errno 22 is retained from libbpf probing, not failed load. Inputs: every branch, counts 0–63/large counts with same low bits, four seeds, large selectors; fields unchanged. Cycles/load time unmeasured; bounded execution checks only.
- `original-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `current-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `original-report.md`: Eight branches select mask, mixed seed and result addition, then make one
- `current-report.md`: **Evidence:** [compressed sources, IR, objects/disassembly, commands, KVM/verifier logs, translated BPF, native outputs and audited summary](../../../results/proto-loop-counter-width-20261010/) (~2.7 MiB). Initial host report inspected first IR definition instead of named static callee; audit.py corrects metadata from saved IR and retains original runner/summary plus final sources. Guest program/measurements unchanged. Canonical image/library read in place; no whole-image compile/load.
- `docs-cleanup-loop-counter-width-20261010.tar.gz:artifact-counts`: regular_files=6
- `docs-cleanup-loop-counter-width-20261010.tar.gz:artifact-counts`: member_bytes=20111

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-loop-counter-width-20261010.tar.gz.001.csv](docs-cleanup-loop-counter-width-20261010.tar.gz.001.csv).
