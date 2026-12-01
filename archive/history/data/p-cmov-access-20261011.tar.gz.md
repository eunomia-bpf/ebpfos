# p-cmov-access-20261011.tar.gz

Recorded 2026-10-10 from `results/p-cmov-access-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p cmov access 20261011. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-cmov-access-20261011/differential/admission-cmov-source-execution.log`: libbpf: prog 'write_closure_driver': BPF program load failed: -EACCES
- `p-cmov-access-20261011/differential/admission-cmov-source-execution.log`: libbpf: prog 'write_closure_driver': failed to load: -EACCES
- `p-cmov-access-20261011/differential/admission-cmov-source-execution.log`: libbpf: failed to load object '/closure.o'
- `p-cmov-access-20261011/initial-baseline-controls.log`: AssertionError: 0 != 1
- `p-cmov-access-20261011/initial-baseline-controls.log`: FAIL: test_true_and_side_effecting_forms_keep_one_access (__main__.CmovAccess.test_true_and_side_effecting_forms_keep_one_access) (predicate='false', qualifier='')
- `p-cmov-access-20261011/initial-baseline-controls.log`: FAILED (failures=5)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 141 regular files and read 42 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-cmov-access-20261011.tar.gz.001.csv](p-cmov-access-20261011.tar.gz.001.csv).
