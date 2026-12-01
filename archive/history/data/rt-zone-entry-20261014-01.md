# rt-zone-entry-20261014-01

Recorded 2026-10-10 from `results/rt-zone-entry-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt zone entry 20261014 01. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-zone-entry-20261014-01/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-zone-entry-20261014-01/optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-01/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-01/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-01/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-01/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-01/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-01/work/compiler/loop-counts.so", "-p
- `rt-zone-entry-20261014-01/idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-01/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-01/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-01/work/compiler/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-zone-entry-20261014-01/work/linked.bc", "-o", "/worksp
- `rt-zone-entry-20261014-01/types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-01/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-01/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-01/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-01/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-01/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-01/work/compiler/wide-integers.
- `rt-zone-entry-20261014-01/types.log.gz`: {"call_parameters":2,"container_argument_contracts":0,"container_relations":0,"field_accesses":1,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":5,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `rt-zone-entry-20261014-01/subprograms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-01/work/compiler/subprograms.so", "-passes=globaldce,ebpfos-component-subprograms,verify", "/workspaces/repository/results/rt-zone-entry-20261014-01/work/private.bc", "-o", "/workspaces/repository/results/rt-zone-entry-20261014-01/work/context.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 67 regular files and read 19 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-zone-entry-20261014-01.001.csv](rt-zone-entry-20261014-01.001.csv).
