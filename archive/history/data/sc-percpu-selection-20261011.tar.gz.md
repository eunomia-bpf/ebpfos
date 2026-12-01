# sc-percpu-selection-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-percpu-selection-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/CPU-SELECTION-20261011.md](../../archive/experiments/sc-static-calls/CPU-SELECTION-20261011.md):

> Key data. Raw:
> `results/sc-percpu-selection-20261011/`, retained as
> `results/sc-percpu-selection-20261011.tar.gz`: frozen sources, exact commands,
> paired JSON, suite/failed-control logs and saved WK rows. No canonical copies.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-percpu-selection-20261011/indirect_calls-suite.log`: {"bounded_private_writer_variants":15,"dispatch_lowered":false,"fields":2,"indexed_private_storage_variants":13,"mode":"mismatch","nominal_authority_unchanged":true,"overrun_refused":true,"prototype_refused":true,"raw_observer_refused":false,"targets":1,"unknown_input_refused":true}
- `sc-percpu-selection-20261011/initial-indirect_calls-suite.log`: {"bounded_private_writer_variants":15,"dispatch_lowered":false,"fields":2,"indexed_private_storage_variants":13,"mode":"mismatch","nominal_authority_unchanged":true,"overrun_refused":true,"prototype_refused":true,"raw_observer_refused":false,"targets":1,"unknown_input_refused":true}
- `sc-percpu-selection-20261011/after.jsonl`: source_lines.1.writers[0].reason=unmapped_code_residence
- `sc-percpu-selection-20261011/after.jsonl`: source_lines.1.writers[1].reason=unmapped_code_residence
- `sc-percpu-selection-20261011/after.jsonl`: source_lines.1.writers[2].reason=unmapped_code_residence
- `sc-percpu-selection-20261011/retention-files.json`: files..build/sc-percpu-selection-20261011/failed-indirect_calls-controls/write-tables.json.archive=sc-percpu-selection-20261011/build/failed-indirect_calls-controls/write-tables.json
- `sc-percpu-selection-20261011/retention-files.json`: files..build/sc-percpu-selection-20261011/failed-indirect_calls-controls/write-tables.json.bytes=17424
- `sc-percpu-selection-20261011/retention-files.json`: files..build/sc-percpu-selection-20261011/failed-indirect_calls-controls/write-tables.json.sha256=4f9e5ff81edd9370846c18f8974e5369e8a18edc35079c57e7f447f2408340af

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,933 regular files and read 74 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-percpu-selection-20261011/callback-controls.jsonl: JSON parsing failed; preserved diagnostic lines only
- sc-percpu-selection-20261011/initial-callback-controls.jsonl: JSON parsing failed; preserved diagnostic lines only

CSV extracts: [sc-percpu-selection-20261011.tar.gz.001.csv](sc-percpu-selection-20261011.tar.gz.001.csv), [sc-percpu-selection-20261011.tar.gz.002.csv](sc-percpu-selection-20261011.tar.gz.002.csv), [sc-percpu-selection-20261011.tar.gz.003.csv](sc-percpu-selection-20261011.tar.gz.003.csv).
