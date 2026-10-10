# v-const-union-alias-20261009.tar.gz

Recorded 2026-10-10 from `results/v-const-union-alias-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 18,128,896 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Union-alias/fill raw: `results/v-const-union-alias-20261009.tar.gz`
> (whole-image description comparison, unchanged core executable sections/BTF,
> focused tests, separate KVM boots, baseline rejection and initial diagnostics,
> source/binary snapshots). Type source base `b47c9d38` plus these rules; other
> stages frozen from WK `181325`. Execution image #108; kernel admission and
> new-rule admission awaits WK. Canonical IR/BTF/images referenced only.

Recorded command/input/tool observations:

- `v-const-union-alias-20261009/fill-baseline-command.log`: Traceback (most recent call last):
- `v-const-union-alias-20261009/fill-baseline-command.log`: File "/workspaces/repository/tools/componentizer/idioms/test_record_fills.py", line 107, in <module>
- `v-const-union-alias-20261009/fill-baseline-command.log`: if __name__=='__main__':main()

Observed results (source statements, including failed attempts):

- `v-const-union-alias-20261009/fill-baseline-command.log`: AssertionError: outside
- `v-const-union-alias-20261009/fill-regressions-command.log`: AssertionError: outside
- `v-const-union-alias-20261009/differential-final/bpf-argument-types.log`: {"call_parameters":20,"container_relations":0,"field_accesses":4,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":6,"prototypes":0,"read_chain_loads":4,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-const-union-alias-20261009/differential-final/bpf-kvm.log`: ADMITTED btf=13 functions=2 globals=22 instructions=97
- `v-const-union-alias-20261009/differential-complete/stock-verifier.log`: processed 121 insns (limit 1000000) max_states_per_insn 1 total_states 9 peak_states 9 mark_read 0
- `v-const-union-alias-20261009/fill-final/typed.log`: {"call_parameters":20,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-const-union-alias-20261009/fill-final/twice.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}

The extract contains 22,380 observation/field/table rows from 46 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,702 regular files and read 275 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-const-union-alias-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-const-union-alias-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-const-union-alias-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-const-union-alias-20261009/baseline-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-const-union-alias-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-const-union-alias-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-const-union-alias-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-const-union-alias-20261009/compiler-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-const-union-alias-20261009.tar.gz.001.csv](v-const-union-alias-20261009.tar.gz.001.csv), [v-const-union-alias-20261009.tar.gz.002.csv](v-const-union-alias-20261009.tar.gz.002.csv), [v-const-union-alias-20261009.tar.gz.003.csv](v-const-union-alias-20261009.tar.gz.003.csv), [v-const-union-alias-20261009.tar.gz.004.csv](v-const-union-alias-20261009.tar.gz.004.csv), [v-const-union-alias-20261009.tar.gz.005.csv](v-const-union-alias-20261009.tar.gz.005.csv).
