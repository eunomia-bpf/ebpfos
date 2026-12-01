# v-selected-address-20261010.tar.gz

Recorded 2026-10-10 from `results/v-selected-address-20261010.tar.gz`. Run date 2026-10-10 (name); workstream V; stored allocation 21,094,400 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/v-verifier/SELECTED-TABLES-20261010.md](../../../experiments/v-verifier/SELECTED-TABLES-20261010.md):

> Raw: `results/v-selected-address-20261010/`, retained compressed as
> v-selected-address-20261010.tar.gz.
> Key CSV retains verdicts, host counts and the
> failed expectation/prior-compiler control. Raw includes exact derived inputs,
> objects, commands, compiler snapshots and guest logs. Canonical IR/BTF/images
> were read in place. WK alone measures the full-image admission delta.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-selected-address-20261010/focused-kvm.log`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `v-selected-address-20261010/focused-kvm.log`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `v-selected-address-20261010/baseline-abi.log`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":4,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":1,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-selected-address-20261010/differential/bpf-kvm.log`: ADMITTED btf=13 functions=3 globals=3 instructions=91
- `v-selected-address-20261010/differential/stock-verifier.log`: processed 397 insns (limit 1000000) max_states_per_insn 4 total_states 44 peak_states 42 mark_read 0
- `v-selected-address-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=6
- `v-selected-address-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=27
- `v-selected-address-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=20

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 331 regular files and read 178 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [v-selected-address-20261010.tar.gz.001.csv](v-selected-address-20261010.tar.gz.001.csv).
