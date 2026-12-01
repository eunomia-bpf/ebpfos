# sc-lowered-footprints-20261011

Recorded 2026-10-10 from `results/sc-lowered-footprints-20261011`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc lowered footprints 20261011. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-lowered-footprints-20261011/before/tools/componentizer/indirect_calls/README.md`: Unknown writes/values are rejected by completeness analysis before this
- `sc-lowered-footprints-20261011/before/docs/lessons/indirect-callx.md`: The [2026-10-03 I dispatch record](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md), Steps 1–3, predates the later SC diagnosis: twelve canonical first failures were already `callx`. Dispatch removed them, but Step 1 admitted none of those twelve; later target ABI packing exposed another ordering defect, repaired by dispatching before packing. The 999-root sets included 60,770 candidate edges and a maximum 1,368-member open signature. These were static candidates, not executed or proven reachable targets. Raw: `results/i-indirect-20261003/step{1,2,3}/`; native candidate routes were subsequently retired.
- `sc-lowered-footprints-20261011/wk-source-writes.json`: [0].reason=unmapped_code_residence
- `sc-lowered-footprints-20261011/wk-source-writes.json`: [1].reason=unmapped_code_residence
- `sc-lowered-footprints-20261011/wk-source-writes.json`: [2].reason=unmapped_code_residence
- `sc-lowered-footprints-20261011/before/docs/lessons/indirect-callx.md`: Removing the unsupported opcode establishes an instruction-set repair; counting possible targets or loading an empty-slot entry would cheaply overstate closure and source execution. Preserving actual pointer values, updates and closed field-target bodies costs compiler analysis and potentially more verified code. That is today's [function-pointer compilation obligation](../design.md). The separate six-case fixture measures bounded compiled callbacks and a counted native call on its own image, with no dispatch-performance measurement or composed BusyBox execution; it cannot supply the source call removed from the admitted retry. [com
- `sc-lowered-footprints-20261011/before/docs/lessons/indirect-callx.md`: [Design Calls through function pointers](../design.md) requires closed sets and verified BTF-compatible targets; the stock verifier is unchanged.
- `sc-lowered-footprints-20261011/before/docs/lessons/indirect-callx.md`: preserve the failed control and successful host checks; KVM/WK remain pending.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 567 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-lowered-footprints-20261011.001.csv](sc-lowered-footprints-20261011.001.csv).
