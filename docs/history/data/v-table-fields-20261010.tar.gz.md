# v-table-fields-20261010.tar.gz

Recorded 2026-10-10 from `results/v-table-fields-20261010.tar.gz`. Run date 2026-10-10 (name); lane V; stored allocation 14,176,256 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw: results/v-table-fields-20261010.tar.gz (compiler snapshots, two focused source units/stages, host checks, baseline and both KVM controls), results/v-packed-tables-20261010.tar.gz (core inputs/stage diagnostics, frozen compilers, host controls, KVM logs and baseline rejection), results/v-register-results-20261010.tar.gz (compiler snapshots, focused inputs/diagnostics, control bitcode, both KVM serial logs and stock verifier output; includes the initial wrong-name diagnostic), results/v-packed-read-checkpoint-20261010.tar.gz, results/v-frozen-pointer-reads-20261010.tar.gz. Every rule, previous differential result, regression, restriction and evidence path remains in the full table in history.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-table-fields-20261010/differential/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EINVAL
- `v-table-fields-20261010/differential/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EINVAL
- `v-table-fields-20261010/primary-units/functions-0.tsv`: rows=2
- `v-table-fields-20261010/differential-verified-console.log`: {"entry": "byte_index", "paired_cases": 4096, "differences": 0, "distinct_results": 3185}
- `v-table-fields-20261010/core-comparison.json`: [2].instruction_count_kind=8-byte BPF slots
- `v-table-fields-20261010/core-comparison.json`: [3].instruction_count_kind=8-byte BPF slots
- `v-table-fields-20261010/candidate-inat_get_last_prefix_id/types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":1,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}

The extract contains 990 observation/field/table rows from 12 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 171 regular files and read 78 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-table-fields-20261010.tar.gz.001.csv](v-table-fields-20261010.tar.gz.001.csv).
