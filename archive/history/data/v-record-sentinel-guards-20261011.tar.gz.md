# v-record-sentinel-guards-20261011.tar.gz

Recorded 2026-10-10 from `results/v-record-sentinel-guards-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/RECORD-SENTINEL-GUARDS-20261011.md](../../../experiments/v-verifier/RECORD-SENTINEL-GUARDS-20261011.md):

> Raw `results/v-record-sentinel-guards-20261011/`, retained as
> `results/v-record-sentinel-guards-20261011.tar.gz`, contains both compiler
> snapshots, scripts, selected units, emitted objects and complete guest logs.
> Canonical inputs remain referenced in place. The loaded candidate header is
> in `final/compiler/source/componentizer/idioms/constant_record_tables.h`;
> `derived/withdrawn-final-header.h` also retains subsequent untested cleanup.
> Key verdicts and identities.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-record-sentinel-guards-20261011/final/logs/after/1424/assembly-requirements.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/v-sentinel-cursor-20261011/after/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/.build/v-sentinel-cursor-20261011/after/1424/types.bc", "-o", "/workspaces/repository/.build/v-sentinel-cursor-20261011/after/1424/assembly-requirements.bc"], "rc": 0}
- `v-record-sentinel-guards-20261011/final/logs/after/1424/assembly.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/v-sentinel-cursor-20261011/after/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/.build/v-sentinel-cursor-20261011/after/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/.build/v-sentinel-cursor-20261011/after/1424/idioms.bc", "-o", "/workspaces/repository/.build/v-sentinel-cursor-20261011/after/1424/assembly.bc"], "rc": 0}
- `v-record-sentinel-guards-20261011/final/logs/after/1424/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/v-sentinel-cursor-20261011/after/sections.so", "-load-pass-plugin=/workspaces/repository/.build/v-sentinel-cursor-20261011/after/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/v-sentinel-cursor-20261011/after/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/.build/v-sentinel-cursor-20261011/after/1424/driver.bc", "-o", "/workspaces/repository/.build/v-sentinel-cursor-20261011/after/1424/idioms.bc"], "rc": 0}
- `v-record-sentinel-guards-20261011/logs/before/1424/types.gz`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":1,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":1,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-record-sentinel-guards-20261011/summary.json`: [0].error=null
- `v-record-sentinel-guards-20261011/summary.json`: [1].error=null

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 433 regular files and read 37 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-record-sentinel-guards-20261011.tar.gz.001.csv](v-record-sentinel-guards-20261011.tar.gz.001.csv).
