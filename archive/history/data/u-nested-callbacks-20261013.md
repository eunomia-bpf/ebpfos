# u-nested-callbacks-20261013

Recorded 2026-10-10 from `results/u-nested-callbacks-20261013`. Run date 2026-10-13 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/nested-loop-callbacks-20261013.md](../../archive/experiments/u-imports/nested-loop-callbacks-20261013.md):

> Raw: `results/u-nested-callbacks-20261013/`, including compressed complete
> scoped logs, log-capacity retries, guest commands/serials, all differential
> records, selected source/products and the complete compiler header snapshot.
> The CSV extracts identities, verdicts,
> bounds and every paired record. The runner
> replays only selected compilation and guests. Kernel image:
> `11d33b167c3eff45a75a9aaeae7329227c53f093c60fb1d7ebb2984477d41ab2`;
> separate native image:
> `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
> Completed guests use four CPUs/1,024 MiB, LLVM/Clang18.1.3. Compiler headers
> freeze`c6925b715` plus this loop header/registration. Final re-preparation
> checks every scoped object and the fixture remain byte-identical to those
> actually measured. Annotations added **0**, total **1**.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-nested-callbacks-20261013/selected-three-core-scans-_find_next_bit-after.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-nested-callbacks-20261013/selected-three-core-scans-_find_next_bit-after.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-nested-callbacks-20261013/_find_last_bit-after-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T025513Z/types.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T025513Z/abi.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T025513Z/arg-packets.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T025513Z/subprograms.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T025513Z/fences.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T025513Z/wide-integers.so", "-passes=ebpfos-bpf-fences,ebpfos-wide-inte
- `u-nested-callbacks-20261013/_find_last_bit-after-types.log.gz`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `u-nested-callbacks-20261013/bpf-nested-fixture-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 4055554 (timeout)
- `u-nested-callbacks-20261013/bpf-nested-fixture-verifier.log.gz`: processed 923 insns (limit 1000000) max_states_per_insn 8 total_states 104 peak_states 143 mark_read 0
- `u-nested-callbacks-20261013/_find_last_bit-before-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T025513Z/types.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T025513Z/abi.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T025513Z/arg-packets.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T025513Z/subprograms.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T025513Z/fences.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T025513Z/wide-integers.so", "-passes=ebpfos-bpf-fences,ebpfos-wide-inte
- `u-nested-callbacks-20261013/_find_last_bit-before-types.log.gz`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":1,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 108 regular files and read 88 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-nested-callbacks-20261013.001.csv](u-nested-callbacks-20261013.001.csv).
