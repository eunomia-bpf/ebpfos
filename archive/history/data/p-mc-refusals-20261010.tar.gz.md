# p-mc-refusals-20261010.tar.gz

Recorded 2026-10-10 from `results/p-mc-refusals-20261010.tar.gz`. Run date 2026-10-10 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p mc refusals 20261010. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-mc-refusals-20261010/llvm-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `p-mc-refusals-20261010/host-prefix-refusal-failure.log`: FAIL: test_locked_first_instruction_keeps_its_storage_contract (__main__.McRefusal.test_locked_first_instruction_keeps_its_storage_contract) (lead='movq $$0,%r8;', operation='or', bits=8)
- `p-mc-refusals-20261010/host-prefix-refusal-failure.log`: AssertionError: 'locked opcode=OR8' not found in 'error: unlowered x86 assembly: opcode=LOCK_PREFIX; effect instruction requires its lowering: LOCK_PREFIX in probe\n'
- `p-mc-refusals-20261010/host-prefix-refusal-failure.log`: FAIL: test_locked_first_instruction_keeps_its_storage_contract (__main__.McRefusal.test_locked_first_instruction_keeps_its_storage_contract) (lead='movq $$0,%r8;', operation='or', bits=32)
- `p-mc-refusals-20261010/all-120.json`: functions[119].status=unavailable
- `p-mc-refusals-20261010/summary.json`: completed_wk.own_body_admitted=2856
- `p-mc-refusals-20261010/report-wrong-entrypoint.log`: test_batch.py: error: the following arguments are required: --units

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

This is the completed archive of the [assembly-refusal diagnostics](p-mc-refusals-20261010.md). Its [CSV](p-mc-refusals-20261010.tar.gz.001.csv) preserves initial host assertion failures, later control results and paired compilation diagnostics. The initial machine-code classification omitted the LOCK prefix; the corrected host controls retain it. The per-function paired tables remain available by position, but their headings still require interpretation, so the raw is retained. Host controls and refusal diagnostics establish no stock verifier admission or guest execution.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 56 regular files and read 33 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-mc-refusals-20261010/paired-configured-ir.csv: no unambiguous named header; cells retained by position, column meanings need review
- p-mc-refusals-20261010/paired-ir.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-mc-refusals-20261010.tar.gz.001.csv](p-mc-refusals-20261010.tar.gz.001.csv).
