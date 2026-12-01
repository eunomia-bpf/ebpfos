# sc-scheduler-dispatch-20261015

Recorded 2026-10-10 from `results/sc-scheduler-dispatch-20261015`. Run date 2026-10-15 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/SCHEDULER-DISPATCH-20261015.md](../../archive/experiments/sc-static-calls/SCHEDULER-DISPATCH-20261015.md):

> Key counts,
> all function counts,
> each entry's native/stock-interface choice.
> Raw: `results/sc-scheduler-dispatch-20261015/evidence.tar.gz`, including frozen
> compiler sources, failures, commands, generated IR/object/BTF and host outputs.
> Canonical IR/BTF are borrowed in place (`d391012a6ba4` / `2148e80a7b61`);
> LLVM 18.1.3, pahole 1.25. No new KOperation or verifier change.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-scheduler-dispatch-20261015/csv-line-ending-correction.json.gz`: failure=diff --cached --check refused CSV CRLF as trailing whitespace; no ref/index updated
- `sc-scheduler-dispatch-20261015/publication-spec.json.gz`: entries.archive/experiments/sc-static-calls/SCHEDULER-DISPATCH-20261015-counts.csv.kind=file
- `sc-scheduler-dispatch-20261015/publication-spec.json.gz`: entries.archive/experiments/sc-static-calls/SCHEDULER-DISPATCH-20261015-counts.csv.source=/workspaces/repository/.build/sc-scheduler-dispatch-20261015/publication/archive/experiments/sc-static-calls/SCHEDULER-DISPATCH-20261015-counts.csv
- `sc-scheduler-dispatch-20261015/publication.json.gz`: staged.archive/experiments/sc-static-calls/SCHEDULER-DISPATCH-20261015-counts.csv.mode=100644
- `sc-scheduler-dispatch-20261015/publication.json.gz`: staged.archive/experiments/sc-static-calls/SCHEDULER-DISPATCH-20261015-counts.csv.oid=750034535ce0348476bdcb7706631211d29aa076
- `sc-scheduler-dispatch-20261015/publication.json.gz`: staged.archive/experiments/sc-static-calls/SCHEDULER-DISPATCH-20261015-counts.csv.sha256=f9194c773c8b0c4abba92d02dd180336c16baaeaeb3f2ab22c366f533f0f5c32

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 8 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-scheduler-dispatch-20261015.001.csv](sc-scheduler-dispatch-20261015.001.csv).
