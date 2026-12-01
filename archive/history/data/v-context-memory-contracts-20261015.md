# v-context-memory-contracts-20261015

Recorded 2026-10-10 from `results/v-context-memory-contracts-20261015`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/CONTEXT-ARGUMENT-CONTRACTS-20261015.md](../../../experiments/v-verifier/CONTEXT-ARGUMENT-CONTRACTS-20261015.md):

> Raw: `results/v-context-memory-contracts-20261015/`, including paired objects/logs, comparisons, failed preparations and compressed build. Initial preparation omitted the captured native-inline input; the corrected input matches WK's hash. After WK retired its scratch tree, exact cached program prefixes supplied the completed comparison. A separate current-source diagnostic accidentally included foreign, uncommitted includes; the corrected build uses committed source plus only this rule.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-context-memory-contracts-20261015/verdicts.json.gz`: [0].failed_subprogram=null
- `v-context-memory-contracts-20261015/verdicts.json.gz`: [1].failed_subprogram=null
- `v-context-memory-contracts-20261015/verdicts.json.gz`: [0].admitted=false
- `v-context-memory-contracts-20261015/verdicts.json.gz`: [0].own_body_verdict=not_checked
- `v-context-memory-contracts-20261015/baseline/link/4951/types.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/v-required-before-reads-20261015/baseline/types.so", "-load-pass-plugin=/workspaces/repository/.build/v-required-before-reads-20261015/baseline/abi.so", "-load-pass-plugin=/workspaces/repository/.build/v-required-before-reads-20261015/baseline/arg-packets.so", "-load-pass-plugin=/workspaces/repository/.build/v-required-before-reads-20261015/baseline/subprograms.so", "-load-pass-plugin=/workspaces/repository/.build/v-required-before-reads-20261015/baseline/fences.so", "-load-pass-plugin=/workspaces/repository/.build/v-required-before-reads-20261015/baseline/wide-int
- `v-context-memory-contracts-20261015/baseline/link/4951/types.gz`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":1,"fixed_memory_equalities":0,"forward_enums":0,"forwarded_trusted_arguments":0,"global_storage_roots":4,"import_prototypes":0,"indexed_object_arguments":0,"initializer_witnesses":0,"instruction_reader_contracts":0,"integer_pointer_values":1,"koperation_pointer_results":1,"loop_pointer_values":0,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":1,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_poin
- `v-context-memory-contracts-20261015/baseline/link/4951/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/v-required-before-reads-20261015/baseline/loop-counts.so", "-load-pass-plugin=/workspaces/repository/.build/v-required-before-reads-20261015/baseline/sections.so", "-load-pass-plugin=/workspaces/repository/.build/v-required-before-reads-20261015/baseline/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/v-required-before-reads-20261015/baseline/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/.build/v-required-before-reads-20261015/baseline/loads/4951/n

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,791 regular files and read 955 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-context-memory-contracts-20261015.001.csv](v-context-memory-contracts-20261015.001.csv), [v-context-memory-contracts-20261015.002.csv](v-context-memory-contracts-20261015.002.csv), [v-context-memory-contracts-20261015.003.csv](v-context-memory-contracts-20261015.003.csv), [v-context-memory-contracts-20261015.004.csv](v-context-memory-contracts-20261015.004.csv).
