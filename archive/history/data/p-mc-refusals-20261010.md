# p-mc-refusals-20261010

Recorded 2026-10-10 from `results/p-mc-refusals-20261010`. Run date 2026-10-10 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p mc refusals 20261010. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-mc-refusals-20261010/host-prefix-refusal-failure.log`: FAIL: test_locked_first_instruction_keeps_its_storage_contract (__main__.McRefusal.test_locked_first_instruction_keeps_its_storage_contract) (lead='movq $$0,%r8;', operation='or', bits=8)
- `p-mc-refusals-20261010/host-prefix-refusal-failure.log`: AssertionError: 'locked opcode=OR8' not found in 'error: unlowered x86 assembly: opcode=LOCK_PREFIX; effect instruction requires its lowering: LOCK_PREFIX in probe\n'
- `p-mc-refusals-20261010/host-prefix-refusal-failure.log`: FAIL: test_locked_first_instruction_keeps_its_storage_contract (__main__.McRefusal.test_locked_first_instruction_keeps_its_storage_contract) (lead='movq $$0,%r8;', operation='or', bits=32)
- `p-mc-refusals-20261010/host-prefix-refusal-failure.log`: FAIL: test_locked_first_instruction_keeps_its_storage_contract (__main__.McRefusal.test_locked_first_instruction_keeps_its_storage_contract) (lead='movq $$0,%r8;', operation='xor', bits=64)
- `p-mc-refusals-20261010/host-prefix-refusal-failure.log`: AssertionError: 'locked opcode=XOR64' not found in 'error: unlowered x86 assembly: opcode=LOCK_PREFIX; effect instruction requires its lowering: LOCK_PREFIX in probe\n'
- `p-mc-refusals-20261010/host-prefix-refusal-failure.log`: FAILED (failures=9)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The [CSV](p-mc-refusals-20261010.001.csv) records host diagnostics for selected assembly-lowering refusal sites, comparing baseline and candidate requirements. It preserves the initial locked-instruction diagnostic assertions and the later passing host suite. The tests distinguish a LOCK prefix from the operation and storage contract that the following instruction needs. These site inventories and host checks establish no stock admission or guest execution.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 11 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-mc-refusals-20261010.001.csv](p-mc-refusals-20261010.001.csv).
