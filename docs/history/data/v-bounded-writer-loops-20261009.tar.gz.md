# v-bounded-writer-loops-20261009.tar.gz

Recorded 2026-10-10 from `results/v-bounded-writer-loops-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 13,611,008 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Bounded-writer raw: `results/v-bounded-writer-loops-20261009.tar.gz`
> (`global-root-contract-delta.json`, whole-image LLVM logs, `core-observations.json`,
> `byte-writers-verified/`, separate KVM boots/verifier logs, compiler snapshots and
> recipes). The final rule excludes large symbolic loop domains: an initial
> comparison imposed unusable 1 GiB bitmap requirements. Executable bytes and
> source linking types remain unchanged; no separate whole-image load loop ran.
> Core execution, pointer-result admission and WK delta are unmeasured.

Recorded command/input/tool observations:

- `v-bounded-writer-loops-20261009/byte-writers-final/ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !18, splitDebugInlining: false, nameTableKind: None)
- `v-bounded-writer-loops-20261009/byte-writers-final/ir.log`: !24 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-bounded-writer-loops-20261009/byte-writers-final/null-check.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/v-bounded-writer-loops-20261009/compiler/subprograms.so -passes=ebpfos-component-subprograms,verify results/v-bounded-writer-loops-20261009/byte-writers-final/null-typed.bc -disable-output

Observed results (source statements, including failed attempts):

- `v-bounded-writer-loops-20261009/byte-writers-final/null-check.log`: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object
- `v-bounded-writer-loops-20261009/byte-writers-verified/null-check.log`: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object
- `v-bounded-writer-loops-20261009/after-v_loop_byte_outputs-type.log`: {"call_parameters":1,"container_relations":0,"field_accesses":1,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":2,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-bounded-writer-loops-20261009/byte-writers-final/ir.log`: !446 = distinct !DISubprogram(name: "loop_result", scope: !3, file: !3, line: 42, type: !447, scopeLine: 42, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !449)
- `v-bounded-writer-loops-20261009/byte-writers-final/typed.log`: {"call_parameters":18,"container_relations":0,"field_accesses":4,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":1,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":23,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-bounded-writer-loops-20261009/differential-after.log`: {"entry": "v_loop_byte_outputs", "paired_cases": 4096, "differences": 0, "distinct_results": 256}
- `v-bounded-writer-loops-20261009/initial-differential-after/bpf-kvm.log`: ADMITTED btf=13 functions=2 globals=2 instructions=81
- `v-bounded-writer-loops-20261009/initial-differential-after/stock-verifier.log`: processed 2021 insns (limit 1000000) max_states_per_insn 6 total_states 41 peak_states 25 mark_read 0

The extract contains 24,071 observation/field/table rows from 53 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,055 regular files and read 216 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-bounded-writer-loops-20261009/before-contracts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-bounded-writer-loops-20261009/before-global-contracts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-bounded-writer-loops-20261009/after-contracts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-bounded-writer-loops-20261009/after-global-contracts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-bounded-writer-loops-20261009/compiler-source-after/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-bounded-writer-loops-20261009/compiler-source-after/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-bounded-writer-loops-20261009/compiler-source-after/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-bounded-writer-loops-20261009/compiler-source-after/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-bounded-writer-loops-20261009.tar.gz.001.csv](v-bounded-writer-loops-20261009.tar.gz.001.csv), [v-bounded-writer-loops-20261009.tar.gz.002.csv](v-bounded-writer-loops-20261009.tar.gz.002.csv), [v-bounded-writer-loops-20261009.tar.gz.003.csv](v-bounded-writer-loops-20261009.tar.gz.003.csv), [v-bounded-writer-loops-20261009.tar.gz.004.csv](v-bounded-writer-loops-20261009.tar.gz.004.csv).
