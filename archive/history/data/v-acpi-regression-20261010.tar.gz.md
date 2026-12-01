# v-acpi-regression-20261010.tar.gz

Recorded 2026-10-10 from `results/v-acpi-regression-20261010.tar.gz`. Run date 2026-10-10 (name); workstream V; stored allocation 18,841,600 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/v-verifier/ACPI-REGRESSION-20261010.md](../../../experiments/v-verifier/ACPI-REGRESSION-20261010.md):

> LLVM 18.1.3; BPF KVM uses unchanged stock-verifier image #108
> (`48cdc9785170`, SHA256 `7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`).
> The native guest separately boots
> `/workspaces/canonical/20261006-2d3e88d9f/image.bzImage`; canonical IR/BTF/images
> are referenced in place. Key data records final
> verdicts and failed candidates. Raw `results/v-acpi-regression-20261010/`
> contains commands, bitcode, objects and KVM logs, retained compressed as
> v-acpi-regression-20261010.tar.gz.

Recorded command/input/tool observations:

- `v-acpi-regression-20261010/outline-retry-0.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/results/v-acpi-regression-20261010/tables-outline.so -passes=ebpfos-constant-table-loads,verify /workspaces/repository/results/v-acpi-regression-20261010/focused-acpi_pnp_match/optimize.bc -o /workspaces/repository/results/v-acpi-regression-20261010/focused-acpi_pnp_match/outline-sentinel.bc
- `v-acpi-regression-20261010/mux-2.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/results/v-acpi-regression-20261010/types-fixed.so -load-pass-plugin=/workspaces/repository/results/v-acpi-regression-20261010/abi-fixed.so -load-pass-plugin=/workspaces/repository/results/v-acpi-regression-20261010/arg-packets-fixed.so -load-pass-plugin=/workspaces/repository/results/v-acpi-regression-20261010/subprograms.so -load-pass-plugin=/workspaces/repository/results/v-acpi-regression-20261010/fences.so -load-pass-plugin=/workspaces/repository/results/v-acpi-regression-20261010/w

Observed results (source statements, including failed attempts):

- `v-acpi-regression-20261010/stats-kvm.log`: libbpf: prog '__wk_load_test': BPF program load failed: -E2BIG
- `v-acpi-regression-20261010/stats-kvm.log`: libbpf: prog '__wk_load_test': failed to load: -E2BIG
- `v-acpi-regression-20261010/outline-rebased-2.log`: {"call_parameters":20,"container_relations":0,"field_accesses":61,"fixed_memory_equalities":5,"forward_enums":0,"global_storage_roots":2,"import_prototypes":0,"integer_pointer_values":1,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":63,"prototypes":0,"read_chain_loads":123,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-acpi-regression-20261010/outline-rebased-2.log`: void_result_abi map_lsapic_id
- `v-acpi-regression-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=24
- `v-acpi-regression-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=39
- `v-acpi-regression-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=11

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 534 regular files and read 331 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [v-acpi-regression-20261010.tar.gz.001.csv](v-acpi-regression-20261010.tar.gz.001.csv).
