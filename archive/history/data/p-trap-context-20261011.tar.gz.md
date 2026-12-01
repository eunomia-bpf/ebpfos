# p-trap-context-20261011.tar.gz

Recorded 2026-10-10 from `results/p-trap-context-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p trap context 20261011. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-trap-context-20261011/10962-baseline-require.log`: error: unlowered x86 assembly: opcode=TRAP; memory instruction requires its lowering: TRAP in __filemap_remove_folio at line 2152574886
- `p-trap-context-20261011/10962-candidate-require.log`: error: unlowered x86 assembly: opcode=TRAP; typed invalid-opcode exception context and compiled Linux handler required in __filemap_remove_folio at line 2152574886
- `p-trap-context-20261011/10965-baseline-require.log`: error: unlowered x86 assembly: opcode=TRAP; memory instruction requires its lowering: TRAP in filemap_remove_folio at line 2159843712
- `p-trap-context-20261011/scoped-summary.json`: [19].newly_admitted=false
- `p-trap-context-20261011/scoped-summary.json`: [20].newly_admitted=false
- `p-trap-context-20261011/scoped-summary.json`: [21].newly_admitted=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 216 regular files and read 136 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-trap-context-20261011.tar.gz.001.csv](p-trap-context-20261011.tar.gz.001.csv).
