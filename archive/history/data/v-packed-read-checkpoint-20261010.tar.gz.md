# v-packed-read-checkpoint-20261010.tar.gz

Recorded 2026-10-10 from `results/v-packed-read-checkpoint-20261010.tar.gz`. Run date 2026-10-10 (name); workstream V; stored allocation 4,018,176 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> | Rule | Functions newly admitted in WK | Representative differential test |
> |---|---|---|
> | Checkpoint: packed-reader recheck candidate deferred while U tests the typed memory model; no compiler change shipped | 0 claimed; WK unchanged | Not run. Focused LLVM check only; raw candidate and core input in `results/v-packed-read-checkpoint-20261010.tar.gz` |
> | Follow pointer and full-width address-word freezes through closed read graphs; preserve freezes, comparisons, branches and read exclusions | Pending WK. Core `perf_event_groups_first` emits four checked source reads through WK stages, completing the preceding prototype repair. Four repaired V regression drivers still compile | Existing volatile/barrier read control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words; NULL/live links covered. Both source functions and two readers independently accepted, 132 processed instructions under unchanged limits. Baseline rejects nullable memory. Five eligible graphs and six exclusions pass |
> | Recover a promoted pointer's source identity through every real private caller, including another promoted formal; retain logical prototypes and executable values | Pending WK. Core `perf_event_groups_first`, from the 111 unknown-reference-size failures, emits a three-input BTF prototype with its actual `rb_node *` register and no removed cgroup input. Frozen-pointer reads are addressed by the rule above. Four repaired V regression drivers still compile | Existing read control after LLVM argument promotion: 4,096 paired cases in separate native/eBPF KVM b [context excerpt ends]

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-type-current-20261010/15389-types.log`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":2,"import_prototypes":0,"integer_pointer_values":1,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":1,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-type-current-20261010/20818-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":1,"import_prototypes":0,"integer_pointer_values":8,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":8,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-type-current-20261010/7038-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-packed-read-checkpoint-20261010.tar.gz:artifact-counts`: regular_files=38
- `v-packed-read-checkpoint-20261010.tar.gz:artifact-counts`: member_bytes=11759945
- `v-packed-read-checkpoint-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=4

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 38 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-packed-read-checkpoint-20261010.tar.gz.001.csv](v-packed-read-checkpoint-20261010.tar.gz.001.csv).
