# p-module-boundary-20261015

Recorded 2026-10-10 from `results/p-module-boundary-20261015`. Run date 2026-10-15 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

Experiment context and CSV data: [experiments/p-asm-files/native-owned-frames-20261015.md](../../../experiments/p-asm-files/native-owned-frames-20261015.md).

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-module-boundary-20261015/image/linux-final-link.log.gz`: removed VAR 25556 __TRACE_SYSTEM____GFP_RETRY_MAYFAIL_BIT .init.data offset=344760 size=24 source_size=24 matches=0
- `p-module-boundary-20261015/image/linux-final-link.log.gz`: removed VAR 25558 __TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=344784 size=24 source_size=24 matches=0
- `p-module-boundary-20261015/image/linux-final-link.log.gz`: removed VAR 25793 __TRACE_SYSTEM____GFP_RETRY_MAYFAIL_BIT .init.data offset=345552 size=24 source_size=24 matches=0
- `p-module-boundary-20261015/image/linux-final-link.log.gz`: removed VAR 26232 TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=549592 size=8 source_size=8 matches=0
- `p-module-boundary-20261015/image/linux-final-link.log.gz`: kept 66377 types; removed 583 invalid allocation descriptions
- `p-module-boundary-20261015/image/linux-zoffset-symbols.log.gz`: 00000000002ef970 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 30 regular files and read 29 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-module-boundary-20261015.001.csv](p-module-boundary-20261015.001.csv).
