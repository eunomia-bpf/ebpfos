# p-source-df-transfer-20261011.tar.gz

Recorded 2026-10-10 from `results/p-source-df-transfer-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/batch-handoff-20261011.md](../../../experiments/p-asm-files/batch-handoff-20261011.md):

> Key data cites
> `results/p-source-df-transfer-20261011/`, compressed to its adjacent `.tar.gz`.
> LLVM 18.1.3 validates the emitted IR. The compiler source snapshot, commands,
> all-120 report and eight selected original source units are retained; canonical
> IR/BTF/images were read in place. This is an MC pass, not another whole-image
> compile/load batch. WK's completed cross-image comparison has zero losses;
> there is no P regression to repair or new admission attribution here.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-source-df-transfer-20261011/assembly-report.json`: failure_clusters.call requires a linked scalar C register ABI=1
- `p-source-df-transfer-20261011/assembly-report.json`: failure_clusters.exception recovery required at offset 3: type/data 1, fixup section .entry.text offset 5196=1
- `p-source-df-transfer-20261011/assembly-report.json`: failure_clusters.function reads incoming state not bound by its caller ABI: unbound.register.2=1
- `p-source-df-transfer-20261011/wk-rows.json`: [5].admitted=false
- `p-source-df-transfer-20261011/wk-rows.json`: [6].admitted=false
- `p-source-df-transfer-20261011/wk-rows.json`: [7].admitted=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 53 regular files and read 33 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-source-df-transfer-20261011.tar.gz.001.csv](p-source-df-transfer-20261011.tar.gz.001.csv).
