# u-buffer-registration-20261013

Recorded 2026-10-10 from `results/u-buffer-registration-20261013`. Run date 2026-10-13 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is u buffer registration 20261013. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-buffer-registration-20261013/three-originals-copy_uabi_from_kernel_to_xstate.load.log.gz`: libbpf: failed to find BTF for extern 'copy_uabi_to_xstate' [76] section: -2
- `u-buffer-registration-20261013/three-originals-romsignature.load.log.gz`: libbpf: failed to find BTF for extern 'copy_from_kernel_nofault': -2
- `u-buffer-registration-20261013/pci_biosrom_size-native-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T184705Z/types.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T184705Z/abi.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T184705Z/arg-packets.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T184705Z/subprograms.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T184705Z/fences.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T184705Z/wide-integers.so", "-passes=ebpfos-bpf-fences,ebpfos-wide-inte
- `u-buffer-registration-20261013/pci_biosrom_size-native-types.log.gz`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":2,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":1,"indexed_object_arguments":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":2,"prototypes":0,"read_chain_loads":2,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `u-buffer-registration-20261013/pci_biosrom_size-native-types.log.gz`: pointer_result_abi find_oprom
- `u-buffer-registration-20261013/image/linux-final-link.log.gz`: removed VAR 27896 TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=549288 size=8 source_size=8 matches=0
- `u-buffer-registration-20261013/image/linux-final-link.log.gz`: kept 63024 types; removed 578 invalid allocation descriptions
- `u-buffer-registration-20261013/image/linux-zoffset-symbols.log.gz`: 00000000002d9920 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 171 regular files and read 92 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-buffer-registration-20261013.001.csv](u-buffer-registration-20261013.001.csv).
