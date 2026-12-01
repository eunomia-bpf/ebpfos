# v-type-next-20261010.tar.gz

Recorded 2026-10-10 from `results/v-type-next-20261010.tar.gz`. Run date 2026-10-10 (name); workstream V; stored allocation 20,402,176 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw: bound public results (three affected core units, frozen compilers, host checks, separate KVM logs and missing-global failure), results/v-type-next-20261010.tar.gz (two affected WK units/stages, frozen compilers, host checks, separate KVM logs, target-order failure and restricted input samples), nested tables, scalar ABI, packed tables, aggregate returns, packed-read diagnostic, frozen reads.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-type-next-20261010/host-existing/summary.json`: mutable_weak_volatile_atomic_and_mismatched_objects_excluded=true
- `v-type-next-20261010/wk-selected.json`: [0].own_body_verdict=rejected
- `v-type-next-20261010/baseline-HUF_selectDecoder/types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-type-next-20261010/host-existing/twice-ir.log`: br label %table.result
- `v-type-next-20261010/host-existing/twice-ir.log`: table.result:                                     ; preds = %table.next4, %table.element3, %table.element1, %table.element
- `v-type-next-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=9
- `v-type-next-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=33
- `v-type-next-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=8

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 299 regular files and read 152 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-type-next-20261010.tar.gz.001.csv](v-type-next-20261010.tar.gz.001.csv).
