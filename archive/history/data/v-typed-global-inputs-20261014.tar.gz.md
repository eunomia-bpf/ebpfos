# v-typed-global-inputs-20261014.tar.gz

Recorded 2026-10-10 from `results/v-typed-global-inputs-20261014.tar.gz`. Run date 2026-10-14 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/TYPED-FIELD-INPUTS-20261014.md](../../../experiments/v-verifier/TYPED-FIELD-INPUTS-20261014.md):

> Key CSV records every paired verdict, stop,
> object/source hash, execution aggregate and image identity. Raw:
> `results/v-typed-global-inputs-20261014/` (compressed records, KVM archives,
> observer outputs and `checks.tar.gz`). No full-image batch or canonical copy.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-typed-global-inputs-20261014/cache-metrics.json.gz`: elapsed_seconds=42.205531660467386
- `v-typed-global-inputs-20261014/compile/12983/assembly-requirements.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T163005Z/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/.build/wk-busybox-open-scope-20261014T163005Z/source-units/12983/types.bc", "-o", "/workspaces/repository/.build/wk-busybox-open-scope-20261014T163005Z/source-units/12983/assembly-requirements.bc"], "rc": 0}
- `v-typed-global-inputs-20261014/compile/12983/assembly.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T163005Z/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T163005Z/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/.build/wk-busybox-open-scope-20261014T163005Z/source-units/12983/idioms.bc", "-o", "/workspaces/repository/.build/wk-busybox-open-scope-20261014T163005Z/source-units/12983/assembly.bc"], "rc": 0}
- `v-typed-global-inputs-20261014/compile/5809/types.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T163005Z/types.so", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T163005Z/abi.so", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T163005Z/arg-packets.so", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T163005Z/subprograms.so", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T163005Z/fences.so", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T163005Z/wide-integers.so", "-passe
- `v-typed-global-inputs-20261014/compile/5809/types.gz`: {"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":25,"fixed_memory_equalities":0,"forward_enums":0,"forwarded_trusted_arguments":2,"global_storage_roots":1,"import_prototypes":1,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":1,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":19,"prototypes":0,"read_chain_loads":1,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_ad
- `v-typed-global-inputs-20261014/compile/5809/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T163005Z/loop-counts.so", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T163005Z/sections.so", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T163005Z/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T163005Z/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/.build/wk-busybox-open-scope-20261014T163005Z/source-units/5809/native.bc

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 992 regular files and read 739 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-typed-global-inputs-20261014.tar.gz.001.csv](v-typed-global-inputs-20261014.tar.gz.001.csv), [v-typed-global-inputs-20261014.tar.gz.002.csv](v-typed-global-inputs-20261014.tar.gz.002.csv), [v-typed-global-inputs-20261014.tar.gz.003.csv](v-typed-global-inputs-20261014.tar.gz.003.csv), [v-typed-global-inputs-20261014.tar.gz.004.csv](v-typed-global-inputs-20261014.tar.gz.004.csv), [v-typed-global-inputs-20261014.tar.gz.005.csv](v-typed-global-inputs-20261014.tar.gz.005.csv), [v-typed-global-inputs-20261014.tar.gz.006.csv](v-typed-global-inputs-20261014.tar.gz.006.csv), [v-typed-global-inputs-20261014.tar.gz.007.csv](v-typed-global-inputs-20261014.tar.gz.007.csv), [v-typed-global-inputs-20261014.tar.gz.008.csv](v-typed-global-inputs-20261014.tar.gz.008.csv), [v-typed-global-inputs-20261014.tar.gz.009.csv](v-typed-global-inputs-20261014.tar.gz.009.csv), [v-typed-global-inputs-20261014.tar.gz.010.csv](v-typed-global-inputs-20261014.tar.gz.010.csv), [v-typed-global-inputs-20261014.tar.gz.011.csv](v-typed-global-inputs-20261014.tar.gz.011.csv), [v-typed-global-inputs-20261014.tar.gz.012.csv](v-typed-global-inputs-20261014.tar.gz.012.csv).
