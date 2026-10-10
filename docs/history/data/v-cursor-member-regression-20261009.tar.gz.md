# v-cursor-member-regression-20261009.tar.gz

Recorded 2026-10-10 from `results/v-cursor-member-regression-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 36,544,512 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Cursor-member regression raw: `results/v-cursor-member-regression-20261009.tar.gz`
> (exact WK compiler recipe and failure, repaired object, focused call/byte-contract
> tests, separate native/eBPF KVM boots, baseline compiler rejection, compiler
> sources/binaries, stock out-of-object rejection and initial diagnostics).
> The KVM execution image is #108; WK now confirms the caller body above.
> No whole-image load loop ran;
> canonical IR/BTF/images were referenced in place. WK now confirms caller recovery above.

Recorded command/input/tool observations:

- `v-cursor-member-regression-20261009/memory-call-tests-complete/nullable_phi-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: false, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)
- `v-cursor-member-regression-20261009/memory-call-tests-complete/nullable_phi-ir.log`: !11 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-cursor-member-regression-20261009/memory-call-tests-complete/dynamic-check.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/v-cursor-member-regression-20261009/subprograms.so -passes=ebpfos-component-subprograms,verify results/v-cursor-member-regression-20261009/memory-call-tests-complete/dynamic-ordinary.ll -disable-output

Observed results (source statements, including failed attempts):

- `v-cursor-member-regression-20261009/memory-call-tests/image.log`: results/v-cursor-member-regression-20261009/memory-call-tests/source.c:14:25: error: invalid register/token name
- `v-cursor-member-regression-20261009/memory-call-tests-complete/dynamic-check.log`: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object
- `v-cursor-member-regression-20261009/memory-call-tests/image.log`: 1 error generated.
- `v-cursor-member-regression-20261009/memory-call-tests-complete/nullable_phi-ir.log`: !89 = distinct !DISubprogram(name: "invalid", scope: !1, file: !1, line: 20, type: !37, scopeLine: 20, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition, unit: !0, retainedNodes: !20)
- `v-cursor-member-regression-20261009.tar.gz:artifact-counts`: member_bytes=89713882
- `v-cursor-member-regression-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=8
- `v-cursor-member-regression-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=25

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,077 regular files and read 309 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-cursor-member-regression-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-cursor-member-regression-20261009/compiler-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-cursor-member-regression-20261009.tar.gz.001.csv](v-cursor-member-regression-20261009.tar.gz.001.csv), [v-cursor-member-regression-20261009.tar.gz.002.csv](v-cursor-member-regression-20261009.tar.gz.002.csv), [v-cursor-member-regression-20261009.tar.gz.003.csv](v-cursor-member-regression-20261009.tar.gz.003.csv).
