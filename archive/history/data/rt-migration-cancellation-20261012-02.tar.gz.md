# rt-migration-cancellation-20261012-02.tar.gz

Recorded 2026-10-10 from `results/rt-migration-cancellation-20261012-02.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/cancellation-analysis.md](../../archive/experiments/rt-component-runtime/cancellation-analysis.md):

> `results/rt-migration-cancellation-20261012-02/` prepares the same two resident
> code/type graphs and performs eight alternating forward and reverse trials.
> Each trial drains two held original-source callers, copies three current objects,
> and executes a first-export write followed by second-export refusal. A test-only
> change to that applied record's expected target makes its inverse unavailable.
> Cancellation, publication and reopening refuse while the writer remains odd and
> admission remains closed. Eight denied entries leave all observed bytes unchanged.

Recorded command/input/tool observations:

- `rt-migration-cancellation-20261012-02/stale-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-migration-cancellation-20261012-02/stale-ir.log.gz`: !11 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-migration-cancellation-20261012-02/compiler-version.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `rt-migration-cancellation-20261012-02/summary.json.gz`: failures=0
- `rt-migration-cancellation-20261012-02/v2-ir.log.gz`: !949 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-migration-cancellation-20261012-02/stale-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-migration-cancellation-20261012-02/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-migration-cancellation-20261012-02/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-migration-cancellation-20261012-02/work/compiler/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-migration-cancellation-20261012-02/work/stale-source.bc", "-o", "/workspaces/repository/results/rt-migration-cancellation-20261012-02/work/stale-idioms.b
- `rt-migration-cancellation-20261012-02/v2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-migration-cancellation-20261012-02/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-migration-cancellation-20261012-02/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-migration-cancellation-20261012-02/work/v2-idioms.bc", "-o", "/workspaces/repository/results/rt-migration-cancellation-20261012-02/work/v2-assembly.bc"], "rc": 0}
- `rt-migration-cancellation-20261012-02/compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-migration-cancellation-20261012-02/caller-ir.log.gz`: !3362 = !DILocalVariable(name: "error", scope: !3363, file: !3142, line: 21, type: !73)
- `rt-migration-cancellation-20261012-02/caller-ir.log.gz`: !3582 = !DIDerivedType(tag: DW_TAG_member, name: "error", scope: !3571, file: !257, line: 17, baseType: !73, size: 32, offset: 896)
- `rt-migration-cancellation-20261012-02/caller-ir.log.gz`: !3587 = !DILocalVariable(name: "error", scope: !3555, file: !1336, line: 11, type: !73)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 193 regular files and read 133 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-migration-cancellation-20261012-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-migration-cancellation-20261012-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-migration-cancellation-20261012-02/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-migration-cancellation-20261012-02/compiled/export.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-migration-cancellation-20261012-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-migration-cancellation-20261012-02/compiled/storage.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-migration-cancellation-20261012-02/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-migration-cancellation-20261012-02/native/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

10 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-migration-cancellation-20261012-02.tar.gz.001.csv](rt-migration-cancellation-20261012-02.tar.gz.001.csv), [rt-migration-cancellation-20261012-02.tar.gz.002.csv](rt-migration-cancellation-20261012-02.tar.gz.002.csv).
