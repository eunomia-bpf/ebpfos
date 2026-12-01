# v-loaded-address-joins-20261009.tar.gz

Recorded 2026-10-10 from `results/v-loaded-address-joins-20261009.tar.gz`. Run date 2026-10-09 (name); workstream V; stored allocation 9,728,000 bytes.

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
- `v-loaded-address-joins-20261009.tar.gz:artifact-counts`: member_bytes=29805402
- `v-loaded-address-joins-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=11
- `v-loaded-address-joins-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=25

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,393 regular files and read 120 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-loaded-address-joins-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-loaded-address-joins-20261009/baseline-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-loaded-address-joins-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-loaded-address-joins-20261009/compiler-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-loaded-address-joins-20261009.tar.gz.001.csv](v-loaded-address-joins-20261009.tar.gz.001.csv), [v-loaded-address-joins-20261009.tar.gz.002.csv](v-loaded-address-joins-20261009.tar.gz.002.csv), [v-loaded-address-joins-20261009.tar.gz.003.csv](v-loaded-address-joins-20261009.tar.gz.003.csv), [v-loaded-address-joins-20261009.tar.gz.004.csv](v-loaded-address-joins-20261009.tar.gz.004.csv), [v-loaded-address-joins-20261009.tar.gz.005.csv](v-loaded-address-joins-20261009.tar.gz.005.csv).
