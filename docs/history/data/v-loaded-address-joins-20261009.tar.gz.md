# v-loaded-address-joins-20261009.tar.gz

Recorded 2026-10-10 from `results/v-loaded-address-joins-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 9,728,000 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Loaded-address-join raw: `results/v-loaded-address-joins-20261009.tar.gz`
> (whole-image comparison, core BTF/stores/executable sections, WK raw store
> failures, focused tests, separate KVM boots, baseline rejection and initial
> diagnostic, exact sources/binaries). Type base `0345cc29` plus this rule;
> other stages frozen from WK `181325`, execution image #108. Kernel admission
> and new-rule admission awaits WK; canonical files referenced only.

Recorded command/input/tool observations:

- `v-loaded-address-joins-20261009/pointer-join-tests-command.log`: Traceback (most recent call last):
- `v-loaded-address-joins-20261009/pointer-join-tests-command.log`: File "/workspaces/repository/tools/componentizer/idioms/test_union_pointer_slots.py", line 128, in <module>
- `v-loaded-address-joins-20261009/pointer-join-tests-command.log`: if __name__=='__main__':main()

Observed results (source statements, including failed attempts):

- `v-loaded-address-joins-20261009/pointer-join-tests-command.log`: subprocess.CalledProcessError: Command '['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', 'results/v-loaded-address-joins-20261009/pointer-join-tests/typed.bc', '-o', 'results/v-loaded-address-joins-20261009/pointer-join-tests/typed.o']' died with <Signals.SIGABRT: 6>.
- `v-loaded-address-joins-20261009/differential-baseline-command.log`: RuntimeError: bpf KVM did not complete; see raw serial
- `v-loaded-address-joins-20261009/core-input-baseline/functions-0.tsv`: rows=1
- `v-loaded-address-joins-20261009/differential/bpf-argument-types.log`: {"call_parameters":21,"container_relations":0,"field_accesses":4,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":6,"prototypes":0,"read_chain_loads":6,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-loaded-address-joins-20261009/differential/bpf-kvm.log`: ADMITTED btf=13 functions=3 globals=23 instructions=138
- `v-loaded-address-joins-20261009/pointer-join-baseline/twice.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-loaded-address-joins-20261009/6346.verifier.log`: processed 27 insns (limit 1000000) max_states_per_insn 0 total_states 2 peak_states 2 mark_read 0
- `v-loaded-address-joins-20261009/pointer-join-baseline-command.log`: AssertionError: selected_bits

The extract contains 21,149 observation/field/table rows from 28 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,393 regular files and read 119 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-loaded-address-joins-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-loaded-address-joins-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-loaded-address-joins-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-loaded-address-joins-20261009/baseline-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-loaded-address-joins-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-loaded-address-joins-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-loaded-address-joins-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-loaded-address-joins-20261009/compiler-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-loaded-address-joins-20261009.tar.gz.001.csv](v-loaded-address-joins-20261009.tar.gz.001.csv), [v-loaded-address-joins-20261009.tar.gz.002.csv](v-loaded-address-joins-20261009.tar.gz.002.csv), [v-loaded-address-joins-20261009.tar.gz.003.csv](v-loaded-address-joins-20261009.tar.gz.003.csv), [v-loaded-address-joins-20261009.tar.gz.004.csv](v-loaded-address-joins-20261009.tar.gz.004.csv), [v-loaded-address-joins-20261009.tar.gz.005.csv](v-loaded-address-joins-20261009.tar.gz.005.csv).
