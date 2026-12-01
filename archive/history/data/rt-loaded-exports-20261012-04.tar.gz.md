# rt-loaded-exports-20261012-04.tar.gz

Recorded 2026-10-10 from `results/rt-loaded-exports-20261012-04.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/program-root-versus-typed-export.md](../../../docs/lessons/program-root-versus-typed-export.md):

> RT's loading measurement
> reads the loaded program's function records and resident BTF, rather than
> assuming a context root is the implementation. In
> `results/rt-loaded-exports-20261012-04/`, both actual min/max exports are
> global subprogram index 2. Four root/private-helper requests refuse `-EINVAL`,
> and two other-entry requests refuse `-ENOENT`. The compiled resolver selects
> the correct descriptions; 16,384 actual source calls and complete states
> match original Linux exports called directly in a separate native guest.
> These are bootstrap/diagnostic references held by open libbpf objects, not
> the retired native route or complete cross-object publication.

Recorded command/input/tool observations:

- `rt-loaded-exports-20261012-04/runtime-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `rt-loaded-exports-20261012-04/runtime-ir.log.gz`: !37 = distinct !DICompileUnit(language: DW_LANG_C11, file: !38, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-loaded-exports-20261012-04/runtime-ir.log.gz`: !41 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `rt-loaded-exports-20261012-04/component-ir.log.gz`: !979 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-loaded-exports-20261012-04/component-ir.log.gz`: !980 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-loaded-exports-20261012-04/component-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-04/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-04/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-04/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-04/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-04/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-
- `rt-loaded-exports-20261012-04/component-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-04/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-04/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-04/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-04/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-04/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-04/work
- `rt-loaded-exports-20261012-04/component-types.log.gz`: {"call_parameters":4,"container_relations":0,"field_accesses":22,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":23,"prototypes":0,"read_chain_loads":14,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `rt-loaded-exports-20261012-04/native/kernel.log.gz`: calibrate_delay_direct() failed to get a good estimate for loops_per_jiffy.
- `rt-loaded-exports-20261012-04/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-loaded-exports-20261012-04/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 96 regular files and read 68 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-loaded-exports-20261012-04/compiled/runtime-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-exports-20261012-04/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-exports-20261012-04/compiled/roles.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-exports-20261012-04/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-exports-20261012-04/compiled/component-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-exports-20261012-04/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-exports-20261012-04/native/roles.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-exports-20261012-04/native/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [rt-loaded-exports-20261012-04.tar.gz.001.csv](rt-loaded-exports-20261012-04.tar.gz.001.csv).
