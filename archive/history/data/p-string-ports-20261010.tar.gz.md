# p-string-ports-20261010.tar.gz

Recorded 2026-10-10 from `results/p-string-ports-20261010.tar.gz`. Run date 2026-10-10 (name); workstream P; stored allocation 12,673,024 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> String-port raw/CSV: `results/p-string-ports-20261010/` retains the all-120 MC run, six-function WK compilation/load checks, separate native/BPF KVM executions and failed setup controls. LLVM 18.1.3; WK `035509` stages with only the assembly rule changed between arms; both use current discovery of **74** descriptors in matching L1 `39766d799` BTF/image. Stock limits unchanged. All-120 remains **34 definitions/47 aliases/39 unavailable plus one call-context definition**, 79 native inline bindings, no lost definition. No P-owned regression in completed WK; the original six bodies were loaded, never executed, and remained unmeasured at their data binding. WK alone supplies the image headline.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-string-ports-20261010/direction-before/codegen.log`: error: couldn't allocate output register for constraint '{si}' at line 2147500226
- `p-string-ports-20261010/direction-before/codegen.log`: error: couldn't allocate output register for constraint '{si}' at line 2147499870
- `p-string-ports-20261010/wk-targets.json`: [0].own_body_admitted=false
- `p-string-ports-20261010/wk-targets.json`: [1].own_body_admitted=false
- `p-string-ports-20261010/wk-targets.json`: [2].own_body_admitted=false
- `p-string-ports-20261010.tar.gz:artifact-counts`: member_bytes=132833786
- `p-string-ports-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=23
- `p-string-ports-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=29

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 413 regular files and read 151 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [p-string-ports-20261010.tar.gz.001.csv](p-string-ports-20261010.tar.gz.001.csv), [p-string-ports-20261010.tar.gz.002.csv](p-string-ports-20261010.tar.gz.002.csv).
