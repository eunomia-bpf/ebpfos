# sc-record-effect-wrap-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-record-effect-wrap-20261010.tar.gz`. Run date 2026-10-10 (name); workstream SC; stored allocation 4,190,208 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/sc-static-calls/record-effect-wrap.md](../../archive/experiments/sc-static-calls/record-effect-wrap.md):

> Raw: `results/sc-record-effect-wrap-20261010/`, retained as
> `results/sc-record-effect-wrap-20261010.tar.gz` (paired compiler controls,
> commands, frozen sources, build logs and the initial failed control attempt).
> Key data.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-record-effect-wrap-20261010/attempt-1/candidate-final-run.log`: Native fixed-array elements and first flexible-tail element identify containers; bounds and nominal identity remain separate: pass
- `sc-record-effect-wrap-20261010/attempt-1/candidate-final-run.log`: Indexed addresses retain code transport through GEP/select/freeze/PHI; unmarked native storage stays data; pointer types unchanged: pass
- `sc-record-effect-wrap-20261010/attempt-1/candidate-final-run.log`: Integer-derived addresses retain code transport through arithmetic, merges and width changes; clean spans stay data without pointer recovery: pass
- `sc-record-effect-wrap-20261010.tar.gz:artifact-counts`: member_bytes=12671421
- `sc-record-effect-wrap-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1
- `sc-record-effect-wrap-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 129 regular files and read 26 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [sc-record-effect-wrap-20261010.tar.gz.001.csv](sc-record-effect-wrap-20261010.tar.gz.001.csv).
