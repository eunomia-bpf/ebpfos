# p-call-registers-20261010.tar.gz

Recorded 2026-10-10 from `results/p-call-registers-20261010.tar.gz`. Run date 2026-10-10 (name); workstream P; stored allocation 1,970,176 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Register raw/CSV: scoped WK `035509` stages, same compiler with/without native facts. All-120 MC **34/47/39**, zero lost bodies; no separate full compile/load batch. WK next full run supplies admission attribution.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-call-registers-20261010/assembly-report.json`: failure_clusters.call requires a linked scalar C register ABI=1
- `p-call-registers-20261010/assembly-report.json`: failure_clusters.exception recovery required at offset 3: type/data 1, fixup section .entry.text offset 5196=1
- `p-call-registers-20261010/assembly-report.json`: failure_clusters.exception recovery required at offset 97: type/data 3, fixup section .text offset 107=1
- `p-call-registers-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=3
- `p-call-registers-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=2
- `p-call-registers-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_2=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 94 regular files and read 55 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [p-call-registers-20261010.tar.gz.001.csv](p-call-registers-20261010.tar.gz.001.csv).
