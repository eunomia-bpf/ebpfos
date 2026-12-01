# p-wk-readback-20261011.tar.gz

Recorded 2026-10-10 from `results/p-wk-readback-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> WK readback CSV cites
> `results/p-wk-readback-20261011.tar.gz`
> (expanded `results/p-wk-readback-20261011/`), reading completed WK `002309`
> and `020934` tables and their assembly reports. No new compilation or KVM run.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-wk-readback-20261011/initial-diagnostics.log`: A streaming retry retained only admitted names but failed on absent stage:
- `p-wk-readback-20261011/initial-diagnostics.log`: KeyError: 'stage'
- `p-wk-readback-20261011/initial-diagnostics.log`: ps observed PID 2997182 at elapsed 00:27 with RSS 8386020 KiB.
- `p-wk-readback-20261011/summary.json`: assembly_verdicts.verifier_failure=5
- `p-wk-readback-20261011/summary.json`: assembly_verdicts.admitted=10
- `p-wk-readback-20261011/summary.json`: assembly_verdicts.libbpf_failure=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 9 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-wk-readback-20261011/key-data.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-wk-readback-20261011.tar.gz.001.csv](p-wk-readback-20261011.tar.gz.001.csv).
