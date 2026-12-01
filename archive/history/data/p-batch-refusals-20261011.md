# p-batch-refusals-20261011

Recorded 2026-10-10 from `results/p-batch-refusals-20261011`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p batch refusals 20261011. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-batch-refusals-20261011/baseline-refusal-tests.log`: ERROR: test_actual_later_instruction_and_prefix (__main__.BatchRefusals.test_actual_later_instruction_and_prefix) (opcode='CLI')
- `p-batch-refusals-20261011/baseline-refusal-tests.log`: KeyError: 'refused_instruction'
- `p-batch-refusals-20261011/baseline-refusal-tests.log`: test_actual_later_instruction_and_prefix (__main__.BatchRefusals.test_actual_later_instruction_and_prefix) (opcode='CLI') ... ERROR
- `p-batch-refusals-20261011/baseline-refusal-tests.log`: test_actual_later_instruction_and_prefix (__main__.BatchRefusals.test_actual_later_instruction_and_prefix) (opcode='ADD64mr') ... ERROR
- `p-batch-refusals-20261011/baseline-refusal-tests.log`: test_decoder_exception_refusal (__main__.BatchRefusals.test_decoder_exception_refusal) ... ERROR
- `p-batch-refusals-20261011/candidate-refusal-tests.log`: FAIL: test_actual_later_instruction_and_prefix (__main__.BatchRefusals.test_actual_later_instruction_and_prefix) (opcode='ADD64mr')
- `p-batch-refusals-20261011/candidate-refusal-tests.log`: AssertionError: {'opcode': 'LOCK_PREFIX', 'prefixes': 0} != {'opcode': 'ADD64mr', 'prefixes': 16}
- `p-batch-refusals-20261011/candidate-refusal-tests.log`: FAILED (failures=1)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 13 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-batch-refusals-20261011.001.csv](p-batch-refusals-20261011.001.csv).
