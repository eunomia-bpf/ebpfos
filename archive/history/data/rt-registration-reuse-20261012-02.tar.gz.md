# rt-registration-reuse-20261012-02.tar.gz

Recorded 2026-10-10 from `results/rt-registration-reuse-20261012-02.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/README.md](../../archive/experiments/rt-component-runtime/README.md):

> ```sh
> python3 archive/experiments/rt-component-runtime/run_layout.py --grow-samples --registration-reuse fixed --out results/rt-registration-NEW
> python3 archive/experiments/rt-component-runtime/run_layout.py --grow-samples --recovery journal-fixed --out results/rt-registration-rollback-NEW
> python3 archive/experiments/rt-component-runtime/run_layout.py --reorder-layout --runtime-handover --out results/rt-registration-handover-NEW
> python3 archive/experiments/rt-component-runtime/extract_registrations.py --before results/rt-registration-reuse-20261012-01 \
>   --pilot results/rt-registration-reuse-20261012-02 --run results/rt-registration-NEW \
>   --rollback results/rt-registration-rollback-NEW --handover results/rt-registration-handover-NEW
> ```

Recorded command/input/tool observations:

- `rt-registration-reuse-20261012-02/stale-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-registration-reuse-20261012-02/stale-ir.log.gz`: !11 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-registration-reuse-20261012-02/compiler-version.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `rt-registration-reuse-20261012-02/summary.json.gz`: failures=0
- `rt-registration-reuse-20261012-02/v2-ir.log.gz`: !949 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-registration-reuse-20261012-02/stale-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-registration-reuse-20261012-02/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-registration-reuse-20261012-02/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-registration-reuse-20261012-02/work/compiler/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-registration-reuse-20261012-02/work/stale-source.bc", "-o", "/workspaces/repository/results/rt-registration-reuse-20261012-02/work/stale-idioms.bc"], "rc": 0}
- `rt-registration-reuse-20261012-02/v2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-registration-reuse-20261012-02/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-registration-reuse-20261012-02/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-registration-reuse-20261012-02/work/v2-idioms.bc", "-o", "/workspaces/repository/results/rt-registration-reuse-20261012-02/work/v2-assembly.bc"], "rc": 0}
- `rt-registration-reuse-20261012-02/compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-registration-reuse-20261012-02/caller-ir.log.gz`: !3589 = !DILocalVariable(name: "error", scope: !3590, file: !3371, line: 21, type: !30)
- `rt-registration-reuse-20261012-02/caller-ir.log.gz`: !3811 = !DIDerivedType(tag: DW_TAG_member, name: "error", scope: !3800, file: !275, line: 17, baseType: !30, size: 32, offset: 896)
- `rt-registration-reuse-20261012-02/caller-ir.log.gz`: !3816 = !DILocalVariable(name: "error", scope: !3784, file: !1398, line: 11, type: !30)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 209 regular files and read 145 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-registration-reuse-20261012-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registration-reuse-20261012-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registration-reuse-20261012-02/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registration-reuse-20261012-02/compiled/export.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registration-reuse-20261012-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registration-reuse-20261012-02/compiled/transactions.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registration-reuse-20261012-02/compiled/registrations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registration-reuse-20261012-02/compiled/storage.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

14 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-registration-reuse-20261012-02.tar.gz.001.csv](rt-registration-reuse-20261012-02.tar.gz.001.csv), [rt-registration-reuse-20261012-02.tar.gz.002.csv](rt-registration-reuse-20261012-02.tar.gz.002.csv).
