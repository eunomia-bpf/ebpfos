# v-memory-inline-callers-20261011.tar.gz

Recorded 2026-10-10 from `results/v-memory-inline-callers-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/MEMORY-CALL-NORECURSE-20261011.md](../../../experiments/v-verifier/MEMORY-CALL-NORECURSE-20261011.md):

> Key data and
> paired observations cite
> `results/v-memory-inline-callers-20261011/`, compressed as its adjacent
> `.tar.gz`: compiler sources, scoped inputs/lowering, executed artifacts and
> guest logs. Canonical IR/BTF/images remain references. The earlier screen's
> xattr baseline CSV label is corrected against its retained codegen log.

Recorded command/input/tool observations:

- `v-memory-inline-callers-20261011/host/control-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-memory-inline-callers-20261011/host/control-ir.log`: !18 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `v-memory-inline-callers-20261011/compiler-source/componentizer/BTF-TYPES.md`: and tags, a skipped ABI mismatch, and repeated-pass idempotence:
- `v-memory-inline-callers-20261011/compiler-source/componentizer/idioms/README.md`: now passes with 32 bytes of backing rather than 64; 16 bytes remain rejected.
- `v-memory-inline-callers-20261011/differential.log`: {"entry": "memory_step", "paired_cases": 8192, "differences": 0, "distinct_results": 8000}
- `v-memory-inline-callers-20261011/candidate-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-memory-inline-callers-20261011/differential/bpf-kvm.log`: ADMITTED btf=13 functions=4 globals=4 instructions=109
- `v-memory-inline-callers-20261011/compiler-source/componentizer/migrate/README.md`: reverse projections,224 invalid extent/null/overlap requests and80
- `v-memory-inline-callers-20261011/compiler-source/componentizer/migrate/README.md`: invalid requests with unchanged target. The report independently reconstructs
- `v-memory-inline-callers-20261011/control-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,058 regular files and read 102 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-memory-inline-callers-20261011/binding.csv: no unambiguous named header; cells retained by position, column meanings need review
- v-memory-inline-callers-20261011/compiler-source/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-memory-inline-callers-20261011/compiler-source/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-memory-inline-callers-20261011.tar.gz.001.csv](v-memory-inline-callers-20261011.tar.gz.001.csv), [v-memory-inline-callers-20261011.tar.gz.002.csv](v-memory-inline-callers-20261011.tar.gz.002.csv), [v-memory-inline-callers-20261011.tar.gz.003.csv](v-memory-inline-callers-20261011.tar.gz.003.csv).
