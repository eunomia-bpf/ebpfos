# v-memory-call-abi-20261011.tar.gz

Recorded 2026-10-10 from `results/v-memory-call-abi-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/MEMORY-CALL-ABI-20261011.md](../../../experiments/v-verifier/MEMORY-CALL-ABI-20261011.md):

> Key data and
> all final paired observations cite
> `results/v-memory-call-abi-20261011/`, compressed as the adjacent `.tar.gz`:
> compiler sources/build commands, coherent selected inputs, baseline/candidate
> lowering, executed artifacts, both guest logs and verifier output.
> Canonical IR/BTF/images are referenced in place.

Recorded command/input/tool observations:

- `v-memory-call-abi-20261011/constant-regression/binding-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-memory-call-abi-20261011/constant-regression/binding-ir.log`: !15 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-memory-call-abi-20261011/constant-regression/constant-external-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-memory-call-abi-20261011/compiler-source/tools/componentizer/BTF-TYPES.md`: and tags, a skipped ABI mismatch, and repeated-pass idempotence:
- `v-memory-call-abi-20261011/compiler-source/tools/componentizer/idioms/README.md`: now passes with 32 bytes of backing rather than 64; 16 bytes remain rejected.
- `v-memory-call-abi-20261011/aggregate-final-check.log`: REGISTER_RESULT_INLINE pair
- `v-memory-call-abi-20261011/aggregate-final-check.log`: local PASS
- `v-memory-call-abi-20261011/aggregate-final-check.log`: public PASS
- `v-memory-call-abi-20261011/source-identity.json`: files..build/v-memory-call-abi-20261011/compiler/tools/componentizer/sections/pass.cpp=8568c6a29887add3cefe8b8897c4be32bcd8f6a334d7e0f52a01c5442b18c8a3
- `v-memory-call-abi-20261011/source-identity.json`: files..build/v-memory-call-abi-20261011/compiler/tools/componentizer/static_calls/pass.cpp=39c7c8615a16baeda3f82f36fbaca064c660dcfc389a0285742aa9dbbd0b4947
- `v-memory-call-abi-20261011/sysctl-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,042 regular files and read 187 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-memory-call-abi-20261011/compiler-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-memory-call-abi-20261011/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-memory-call-abi-20261011.tar.gz.001.csv](v-memory-call-abi-20261011.tar.gz.001.csv), [v-memory-call-abi-20261011.tar.gz.002.csv](v-memory-call-abi-20261011.tar.gz.002.csv), [v-memory-call-abi-20261011.tar.gz.003.csv](v-memory-call-abi-20261011.tar.gz.003.csv).
