# v-typed-load-origins-20261015

Recorded 2026-10-10 from `results/v-typed-load-origins-20261015`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/NATIVE-OBJECT-DEMAND-20261015.md](../../../experiments/v-verifier/NATIVE-OBJECT-DEMAND-20261015.md):

> Raw `results/v-typed-load-origins-20261015/`: exact WK inputs, paired source
> authority/verdicts, compressed KVM output and checked build archive. Both arms
> borrow ELF988f12e4169d /bootc431e6a202d5; baseline binaries are81802fe06’s
> retained candidates, with common tools/limits. Failed setup, terminal-trap
> TEST_RUN refusal and a non-discriminating differential variant are retained
> without credit. No kernel, storage, per-CPU or KOperation change.
> WK acceptance and common in-place execution remain pending.

Recorded command/input/tool observations:

- `v-typed-load-origins-20261015/differential/wrong-type-serial.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `v-typed-load-origins-20261015/differential/wrong-map-serial.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `v-typed-load-origins-20261015/differential/untyped-control-serial.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `v-typed-load-origins-20261015/verdicts-1.json.gz`: [0].subprogram_verdicts[0].verdict=rejected
- `v-typed-load-origins-20261015/verdicts-1.json.gz`: [0].failed_subprogram=task_rq_unlock
- `v-typed-load-origins-20261015/tool-and-input-identities.json.gz`: wk-tools/loop-counts.so.bytes=947584
- `v-typed-load-origins-20261015/tool-and-input-identities.json.gz`: wk-tools/loop-counts.so.sha256=fa523463af00e71adbd0fcd045108292bf74596d0ce24b8a90827daa2b781350
- `v-typed-load-origins-20261015/verdicts-1.json.gz`: [0].admitted=false
- `v-typed-load-origins-20261015/differential/attempt-02/oracle-types.log.gz`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":1,"fixed_memory_equalities":0,"forward_enums":0,"forwarded_trusted_arguments":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"initializer_witnesses":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":1,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_poin
- `v-typed-load-origins-20261015/differential/attempt-02/oracle-null.log.gz`: LLVM ERROR: checked NULL uses require matching-image KOperation bindings
- `v-typed-load-origins-20261015/differential/attempt-02/oracle-null.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/v-typed-load-origins-20261015/wk-tools/null-checks.so -passes=ebpfos-checked-null-uses,verify /workspaces/repository/.build/v-typed-load-origins-20261015/differential/oracle-types.bc -o /workspaces/repository/.build/v-typed-load-origins-20261015/differential/oracle-null.bc

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 412 regular files and read 355 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-typed-load-origins-20261015.001.csv](v-typed-load-origins-20261015.001.csv), [v-typed-load-origins-20261015.002.csv](v-typed-load-origins-20261015.002.csv), [v-typed-load-origins-20261015.003.csv](v-typed-load-origins-20261015.003.csv), [v-typed-load-origins-20261015.004.csv](v-typed-load-origins-20261015.004.csv), [v-typed-load-origins-20261015.005.csv](v-typed-load-origins-20261015.005.csv), [v-typed-load-origins-20261015.006.csv](v-typed-load-origins-20261015.006.csv), [v-typed-load-origins-20261015.007.csv](v-typed-load-origins-20261015.007.csv), [v-typed-load-origins-20261015.008.csv](v-typed-load-origins-20261015.008.csv), [v-typed-load-origins-20261015.009.csv](v-typed-load-origins-20261015.009.csv), [v-typed-load-origins-20261015.010.csv](v-typed-load-origins-20261015.010.csv), [v-typed-load-origins-20261015.011.csv](v-typed-load-origins-20261015.011.csv), [v-typed-load-origins-20261015.012.csv](v-typed-load-origins-20261015.012.csv).
