# v-byte-count-loop-20261012.tar.gz

Recorded 2026-10-10 from `results/v-byte-count-loop-20261012.tar.gz`. Run date 2026-10-12 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/BUFFER-READER-REGRESSIONS-20261012.md](../../../experiments/v-verifier/BUFFER-READER-REGRESSIONS-20261012.md):

> # Counted reader regressions
>
> Raw: `results/v-buffer-reader-20261012/`, `results/v-buffer-pairing-20261012/` and `results/v-byte-count-loop-20261012/`; key CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Infer byte spans for copying operations; retain probe-only contracts for read-only count/cursor loops | Pending WK; 21 of its 26 admission losses reach the five affected readers | 2,048 separate-native KVM pairs, zero differences; reader, copy and read-helper bodies independently admit |
> | Refuse a shared count when other scalar arguments delimit buffer addresses | Pending WK; addresses the misplaced contracts reached by the remaining LZ4 regression | 2,048 separate-native offset-copy pairs, zero differences; 13 host cases |
> | Require matching count decrements and byte-cursor strides when recognizing a counted copy loop | Pending WK; removes the misplaced contract reached by `special_hex_number` | 2,048 separate-native numeric-output pairs, zero differences; 16 description and 29 register-role controls |

Recorded command/input/tool observations:

- `v-byte-count-loop-20261012/host/legacy-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)
- `v-byte-count-loop-20261012/host/legacy-ir.log.gz`: !22 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-byte-count-loop-20261012/host/described-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-byte-count-loop-20261012/differential/stock-verifier.log.gz`: processed 2027 insns (limit 1000000) max_states_per_insn 5 total_states 66 peak_states 57 mark_read 0
- `v-byte-count-loop-20261012/differential/bpf-kvm.log.gz`: ADMITTED btf=13 functions=4 globals=4 instructions=467
- `v-byte-count-loop-20261012/differential.log.gz`: {"entry": "numeric_output", "paired_cases": 2048, "differences": 0, "distinct_results": 2017}
- `v-byte-count-loop-20261012/control-types.log.gz`: {"call_parameters":3,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":1,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-byte-count-loop-20261012/wk-rows.json.gz`: [0].admitted=false
- `v-byte-count-loop-20261012/wk-rows.json.gz`: [1].admitted=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 64 regular files and read 50 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-byte-count-loop-20261012/role-controls.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-byte-count-loop-20261012.tar.gz.001.csv](v-byte-count-loop-20261012.tar.gz.001.csv).
