# u-busybox-next-group-20261013

Recorded 2026-10-10 from `results/u-busybox-next-group-20261013`. Run date 2026-10-13 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is u busybox next group 20261013. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-busybox-next-group-20261013/six-next-layer-_find_last_bit.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -ENOSPC
- `u-busybox-next-group-20261013/six-next-layer-_find_last_bit.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -ENOSPC
- `u-busybox-next-group-20261013/_find_last_bit-after-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T025513Z/types.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T025513Z/abi.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T025513Z/arg-packets.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T025513Z/subprograms.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T025513Z/fences.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T025513Z/wide-integers.so", "-passes=ebpfos-bpf-fences,ebpfos-wide-inte
- `u-busybox-next-group-20261013/_find_last_bit-after-types.log.gz`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `u-busybox-next-group-20261013/ktime_get_coarse_real_ts64_mg-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T025513Z/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T025513Z/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/.build/u-busybox-next-group/ktime_get_coarse_real_ts64_mg/idioms.bc", "-o", "/workspaces/repository/.build/u-busybox-next-group/ktime_get_coarse_real_ts64_mg/assembly.bc"], "rc": 0}
- `u-busybox-next-group-20261013/six-next-layer-ktime_get_coarse_real_ts64_mg.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-busybox-next-group-20261013/six-next-layer-ktime_get_coarse_real_ts64_mg.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-busybox-next-group-20261013/six-next-layer-ktime_get_coarse_real_ts64_mg.load.log.gz`: libbpf: failed to load object '/ktime_get_coarse_real_ts64_mg.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 132 regular files and read 116 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-busybox-next-group-20261013.001.csv](u-busybox-next-group-20261013.001.csv).
