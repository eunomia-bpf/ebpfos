# v-single-symbol-native-20261014.tar.gz

Recorded 2026-10-10 from `results/v-single-symbol-native-20261014.tar.gz`. Run date 2026-10-14 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/SINGLE-SYMBOL-NATIVE-20261014.md](../../../experiments/v-verifier/SINGLE-SYMBOL-NATIVE-20261014.md):

> Raw evidence: `results/v-single-symbol-native-20261014/`; key data: CSV. `scope/records.json.gz` contains the final two scoped KVM failures with real callees. Baselines stop at native import (-6); candidates compile then reject (-13, 13 processed instructions). `checks.tar.gz` retains frozen compiler sources, commands, selected derived units, census and all preparation attempts. LLVM 18.1.3; scoped image SHA256 `2922b6f3174a5d65008254680fb89734b263aea6ae45e0da4f019677cf5c357a`; baseline types plugin `a57c00d5a5d1e559fca19ef13867e5cbd49abcd7dff0f315b752a24a8c53d1b1`, candidate `b31247de57ef2d010c6e22058883d8d6d0447f23a2bdbf9bb8e6592c1b647698`. The frozen candidate precedes U's concurrent forwarded-trust changes.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-single-symbol-native-20261014/differential/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': BPF program load failed: -ENOSPC
- `v-single-symbol-native-20261014/differential/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': failed to load: -ENOSPC
- `v-single-symbol-native-20261014/differential-final/native-kvm.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 1559846 (timeout)
- `v-single-symbol-native-20261014/differential-final/bpf-register-abi.log.gz`: pointer_result_abi public_result
- `v-single-symbol-native-20261014/differential-final/bpf-register-abi.log.gz`: pointer_result_abi mutable_result
- `v-single-symbol-native-20261014/differential-exported/bpf-argument-types.log.gz`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":1,"same_object_pointer_differences":1,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-single-symbol-native-20261014/differential-exported/stock-verifier.log.gz`: processed 124318 insns (limit 1000000) max_states_per_insn 13 total_states 10433 peak_states 401 mark_read 0
- `v-single-symbol-native-20261014/differential-exported/bpf-kvm.log.gz`: ADMITTED btf=13 functions=6 globals=8 instructions=387

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 71 regular files and read 67 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-single-symbol-native-20261014.tar.gz.001.csv](v-single-symbol-native-20261014.tar.gz.001.csv).
