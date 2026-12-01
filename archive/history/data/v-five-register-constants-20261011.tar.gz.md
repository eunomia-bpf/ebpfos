# v-five-register-constants-20261011.tar.gz

Recorded 2026-10-10 from `results/v-five-register-constants-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/FIVE-REGISTER-CONSTANTS-20261011.md](../../../experiments/v-verifier/FIVE-REGISTER-CONSTANTS-20261011.md):

> Key data and
> paired observations cite
> `results/v-five-register-constants-20261011/`, compressed as its adjacent
> `.tar.gz`: source snapshots, scoped inputs, compiler tools, executed artifacts,
> recipes and guest logs. Canonical IR/BTF/images remain references.
> WK's two selected regression cohorts
> recover 207/214 prior losses without isolated rule attribution; six pointer
> rejections remain held for U's field/phase evidence and one root is unchecked
> because guest BTF is unavailable. Whole-image credit awaits WK's full table.

Recorded command/input/tool observations:

- `v-five-register-constants-20261011/host/binding-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-five-register-constants-20261011/host/binding-ir.log`: !15 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-five-register-constants-20261011/host/constant-external-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-five-register-constants-20261011/compiler/tools/componentizer/BTF-TYPES.md`: and tags, a skipped ABI mismatch, and repeated-pass idempotence:
- `v-five-register-constants-20261011/compiler/tools/componentizer/idioms/README.md`: now passes with 32 bytes of backing rather than 64; 16 bytes remain rejected.
- `v-five-register-constants-20261011/baseline-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-five-register-constants-20261011/candidate-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-five-register-constants-20261011/compiler/tools/componentizer/BTF-TYPES.md`: Build and run the C++ LLVM pass with the matching native BTF:
- `v-five-register-constants-20261011/memory-host/self-recursive-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-five-register-constants-20261011/memory-host/weak-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-five-register-constants-20261011/wk-lowering-identity.json`: compiler.loop-counts.so=fcdfd7aa2c4b9b276eff11a330984bfa65d2b701e06ada0ade92c848f1b9fc7a

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,647 regular files and read 482 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-five-register-constants-20261011/compiler/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-five-register-constants-20261011/compiler/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-five-register-constants-20261011.tar.gz.001.csv](v-five-register-constants-20261011.tar.gz.001.csv), [v-five-register-constants-20261011.tar.gz.002.csv](v-five-register-constants-20261011.tar.gz.002.csv), [v-five-register-constants-20261011.tar.gz.003.csv](v-five-register-constants-20261011.tar.gz.003.csv), [v-five-register-constants-20261011.tar.gz.004.csv](v-five-register-constants-20261011.tar.gz.004.csv).
