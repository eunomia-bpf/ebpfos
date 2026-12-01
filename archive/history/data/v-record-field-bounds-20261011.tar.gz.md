# v-record-field-bounds-20261011.tar.gz

Recorded 2026-10-10 from `results/v-record-field-bounds-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/RECORD-FIELD-BOUNDS-20261011.md](../../../experiments/v-verifier/RECORD-FIELD-BOUNDS-20261011.md):

> The first comparison omitted the existing scalar argument pass and failed
> `FUNC_PROTO` size before executing any eBPF case; its logs remain retained.
> The corrected control uses explicit member accesses and the production
> argument lowering. Raw `results/v-record-field-bounds-20261011/`, compressed
> as `results/v-record-field-bounds-20261011.tar.gz`, retains both attempts,
> commands, compiler artifacts, derived units and guest logs. Canonical
> IR/BTF/images are referenced in place. Key CSV,
> paired outputs.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-record-field-bounds-20261011/differential-prototype-mismatch/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EINVAL
- `v-record-field-bounds-20261011/differential-prototype-mismatch/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EINVAL
- `v-record-field-bounds-20261011/differential/bpf-kvm.log`: ADMITTED btf=13 functions=4 globals=4 instructions=97
- `v-record-field-bounds-20261011/differential/stock-verifier.log`: processed 95 insns (limit 1000000) max_states_per_insn 0 total_states 5 peak_states 5 mark_read 0
- `v-record-field-bounds-20261011/logs/final/982/types.gz`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":1,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-record-field-bounds-20261011/summary.json`: [0].error=null
- `v-record-field-bounds-20261011/summary.json`: [1].error=null

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 363 regular files and read 72 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-record-field-bounds-20261011.tar.gz.001.csv](v-record-field-bounds-20261011.tar.gz.001.csv).
