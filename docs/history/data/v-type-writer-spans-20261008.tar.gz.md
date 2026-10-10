# v-type-writer-spans-20261008.tar.gz

Recorded 2026-10-10 from `results/v-type-writer-spans-20261008.tar.gz`. Run date 2026-10-08 (name); lane V; stored allocation 1,712,128 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Bitfield-storage raw: `results/v-type-writer-spans-20261008.tar.gz`
> (`host-*`, `record-regression-current/`, `differential*/`, `baseline/`, `core-*`, `whole-*.log`,
> `rule-checks.json`, `differential-coverage.json`, `wk-observation.json`,
> compiler snapshots/patch, `diagnostics/`). Whole-image LLVM verification passed;
> the isolated parameter-tag count remains 8,265 and does not measure contract strength.
> Original `ptrace_fill_bp_fields` retains its source ABI and executable bytes;
> its admission and execution remain unmeasured. Stock rules and limits remain.

Recorded command/input/tool observations:

- `v-type-writer-spans-20261008/diagnostics/core-assembly-diagnostic.log`: 0.	Program arguments: opt-18 -load-pass-plugin .build/wk-whole-kernel/20261008T151701Z/kop-bindings.so -load-pass-plugin .build/wk-whole-kernel/20261008T151701Z/assembly.so -passes=ebpfos-koperation-bindings,p-x86-lower,verify .build/v-type-writer-spans-20261008/core/idioms.bc -o .build/v-type-writer-spans-20261008/core/source.bc
- `v-type-writer-spans-20261008/diagnostics/host-final/ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !32, splitDebugInlining: false, nameTableKind: None)
- `v-type-writer-spans-20261008/diagnostics/host-final/ir.log`: !38 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `v-type-writer-spans-20261008/diagnostics/core-assembly-diagnostic.log`: LLVM ERROR: P_X86_TABLE is required
- `v-type-writer-spans-20261008/diagnostics/host-final/bitfield-abi-build.log`: results/v-type-writer-spans-20261008/host-final/bitfield-abi.cpp:12:50: error: member access into incomplete type 'llvm::Module'
- `v-type-writer-spans-20261008/diagnostics/core-assembly-diagnostic.log`: 0.	Program arguments: opt-18 -load-pass-plugin .build/wk-whole-kernel/20261008T151701Z/kop-bindings.so -load-pass-plugin .build/wk-whole-kernel/20261008T151701Z/assembly.so -passes=ebpfos-koperation-bindings,p-x86-lower,verify .build/v-type-writer-spans-20261008/core/idioms.bc -o .build/v-type-writer-spans-20261008/core/source.bc
- `v-type-writer-spans-20261008/diagnostics/core-assembly-diagnostic.log`: #9 0x000070de89c923a8 (anonymous namespace)::Lower::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) x86_ir_pass.cpp:0:0
- `v-type-writer-spans-20261008.tar.gz:artifact-counts`: regular_files=479
- `v-type-writer-spans-20261008.tar.gz:artifact-counts`: member_bytes=8980082
- `v-type-writer-spans-20261008.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=70

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 479 regular files and read 279 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-type-writer-spans-20261008/changed-contracts.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-type-writer-spans-20261008.tar.gz.001.csv](v-type-writer-spans-20261008.tar.gz.001.csv).
