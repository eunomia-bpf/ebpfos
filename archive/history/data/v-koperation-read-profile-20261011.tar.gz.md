# v-koperation-read-profile-20261011.tar.gz

Recorded 2026-10-10 from `results/v-koperation-read-profile-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/KOPERATION-READ-BOUNDS-20261011.md](../../../experiments/v-verifier/KOPERATION-READ-BOUNDS-20261011.md):

> The repeat uses `results/v-koperation-read-profile-20261011/`, compressed as
> `results/v-koperation-read-profile-20261011.tar.gz`. Two scoped hash bodies
> again change only prototype tags; no original-body loads or WK gains are
> claimed. The existing regression now includes two actual MC-lifter controls
> (15 host cases total), retaining the eight-byte pointee and excluding a void
> promotion. The withdrawn candidate fails the suite. Final KVM control: 8,000
> distinct six-word tuples, 28 processed verifier instructions. Same LLVM/L1
> and separate-native image identities as above; key data joins the adjacent CSV.

Recorded command/input/tool observations:

- `v-koperation-read-profile-20261011/host/lifted-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !13, splitDebugInlining: false, nameTableKind: None)
- `v-koperation-read-profile-20261011/host/lifted-ir.log`: !23 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-koperation-read-profile-20261011/host-initial/lifted-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !12, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-koperation-read-profile-20261011/differential/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-koperation-read-profile-20261011/differential/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EACCES
- `v-koperation-read-profile-20261011/differential/bpf-kvm.log`: libbpf: failed to load object '/program.o'
- `v-koperation-read-profile-20261011/wk-selected.jsonl`: source_lines.7.subprogram_verdicts[1].subprogram=2
- `v-koperation-read-profile-20261011/wk-selected.jsonl`: source_lines.7.subprogram_verdicts[1].verdict=admitted
- `v-koperation-read-profile-20261011/wk-selected.jsonl`: source_lines.7.verdict_cache_key=b153cd9f28375d46de36d46f8a33f4461a1a8a68d000bbb5d89d6f41135fb0ff

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,216 regular files and read 122 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-koperation-read-profile-20261011/compiler/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-koperation-read-profile-20261011/compiler/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-koperation-read-profile-20261011.tar.gz.001.csv](v-koperation-read-profile-20261011.tar.gz.001.csv), [v-koperation-read-profile-20261011.tar.gz.002.csv](v-koperation-read-profile-20261011.tar.gz.002.csv), [v-koperation-read-profile-20261011.tar.gz.003.csv](v-koperation-read-profile-20261011.tar.gz.003.csv).
