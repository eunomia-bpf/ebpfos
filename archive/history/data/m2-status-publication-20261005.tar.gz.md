# m2-status-publication-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-status-publication-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 225,280 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-unified-rounds.md](../../../docs/history/m2-busybox-unified-rounds.md):

> | Blocking callee | Roots affected | Form class |
> | --- | ---: | --- |
> | write_ibpb | 808 | unavailable_native_import |
> | asm_load_gs_index | 2 | unavailable_native_import |
> | blake2s_compress_avx512 | 2 | unavailable_native_import |
>
> Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-status-publication-20261005.tar.gz/completed-report/import-hubs.tsv`.
>
> Native kfunc permission rejections: 3 load cases.

Recorded command/input/tool observations:

- `m2-status-publication-20261005/r-composed/composed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 14:58:21 UTC 2026
- `m2-status-publication-20261005/r-composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 14:58:21 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-status-publication-20261005/checkpoint-status-preview.md`: | codegen | 18 | <inline asm>:1:2: error: invalid register/token name 5; register_constraint_output:{rsp} 3 |
- `m2-status-publication-20261005/checkpoint-status-preview.md`: | lower | 1 | LLVM ERROR: Instruction Combining did not reach a fixpoint after 1 iterations 1 |
- `m2-status-publication-20261005/checkpoint-status-preview.md`: Emitted 143; stock admitted 22; native permission rejections 1. Full diagnostics: `results/m2-current-260-20261005.tar.gz/current/report/summary.json`.
- `m2-status-publication-20261005/status-preview.md`: | codegen | 18 | <inline asm>:1:2: error: invalid register/token name 5; register_constraint_output:{rsp} 3 |
- `m2-status-publication-20261005/status-preview.md`: | lower | 1 | LLVM ERROR: Instruction Combining did not reach a fixpoint after 1 iterations 1 |
- `m2-status-publication-20261005/status-preview.md`: Emitted 143; stock admitted 22; native permission rejections 3. Full diagnostics: `results/m2-status-publication-20261005/completed-report/summary.json`.

The extract contains 31,320 observation/field/table rows from 11 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 20 regular files and read 18 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-status-publication-20261005.tar.gz.001.csv](m2-status-publication-20261005.tar.gz.001.csv), [m2-status-publication-20261005.tar.gz.002.csv](m2-status-publication-20261005.tar.gz.002.csv), [m2-status-publication-20261005.tar.gz.003.csv](m2-status-publication-20261005.tar.gz.003.csv), [m2-status-publication-20261005.tar.gz.004.csv](m2-status-publication-20261005.tar.gz.004.csv).
