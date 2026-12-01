# v-linked-call-abi-20261011.tar.gz

Recorded 2026-10-10 from `results/v-linked-call-abi-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/SHARED-MEMORY-ABI-20261011.md](../../../experiments/v-verifier/SHARED-MEMORY-ABI-20261011.md):

> Key CSV, paired observations. Raw `results/v-linked-call-abi-20261011/`, compressed as `results/v-linked-call-abi-20261011.tar.gz`: frozen sources/binaries, scoped inputs/stages, host controls, executed artifacts and complete guest/verifier logs. Canonical IR/BTF/images stayed in place; WK remains the sole whole-image batch.

Recorded command/input/tool observations:

- `v-linked-call-abi-20261011/host-final/control-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-linked-call-abi-20261011/host-final/control-ir.log`: !18 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-linked-call-abi-20261011/host-final/shared-control-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-linked-call-abi-20261011/host-final/unknown-assembly-check.log`: error: unlowered x86 assembly: MC assembly: caller template did not assemble in apply
- `v-linked-call-abi-20261011/btf-ids-baseline-codegen.log`: error: kernel-src/kernel/bpf/btf.c:7490:8: in function btf_struct_ids_match i1 (ptr, ptr, ptr, i32, ptr): 0x5d4069cbefb0: i64 = GlobalAddress<ptr @btf_struct_walk> 0, kernel-src/kernel/bpf/btf.c:7490:8 too many arguments
- `v-linked-call-abi-20261011/control-baseline.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-linked-call-abi-20261011/btf-ids-candidate-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-linked-call-abi-20261011/btf-ids-candidate-types.log`: pointer_result_abi btf_type_skip_modifiers
- `v-linked-call-abi-20261011/wk-regression-verdicts.json`: [3].verdict_cache_key=2a171a0c83a02e2c38024256447b1cbf7db1850a863ac5199c2d1d2e2f8defef
- `v-linked-call-abi-20261011/launch-observation.txt`: The initial driver then failed FileNotFoundError for btf.bc; completed attached-session retries are recorded separately.
- `v-linked-call-abi-20261011/wk-21382-codegen.log.gz`: error: kernel-src/kernel/bpf/btf.c:7412:9: in function __ebpfos_null_args_btf_struct_access_7 i32 (ptr, ptr, ptr, ptr, ptr): 0x5f88159d4410: i64 = GlobalAddress<ptr @btf_struct_walk> 0, kernel-src/kernel/bpf/btf.c:7412:9 too many arguments

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,081 regular files and read 357 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-linked-call-abi-20261011/baseline-compiler/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-linked-call-abi-20261011/baseline-compiler/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-linked-call-abi-20261011/inspect/functions-0.tsv: scalar small_rows[2][2] too large for a key-data record
- v-linked-call-abi-20261011/inspect/functions-0.tsv: scalar small_rows[3][2] too large for a key-data record
- v-linked-call-abi-20261011/inspect/functions-0.tsv: scalar small_rows[5][2] too large for a key-data record
- v-linked-call-abi-20261011/compiler/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-linked-call-abi-20261011/compiler/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-linked-call-abi-20261011.tar.gz.001.csv](v-linked-call-abi-20261011.tar.gz.001.csv), [v-linked-call-abi-20261011.tar.gz.002.csv](v-linked-call-abi-20261011.tar.gz.002.csv), [v-linked-call-abi-20261011.tar.gz.003.csv](v-linked-call-abi-20261011.tar.gz.003.csv), [v-linked-call-abi-20261011.tar.gz.004.csv](v-linked-call-abi-20261011.tar.gz.004.csv), [v-linked-call-abi-20261011.tar.gz.005.csv](v-linked-call-abi-20261011.tar.gz.005.csv).
