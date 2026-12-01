# rt-owned-journal-20261012-04.tar.gz

Recorded 2026-10-10 from `results/rt-owned-journal-20261012-04.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/owned-journal-analysis.md](../../archive/experiments/rt-component-runtime/owned-journal-analysis.md):

> `results/rt-owned-journal-20261012-04/` uses the reordered-sample layout: each
> sample swaps timestamp/value and the parent gains an eight-byte prefix. BTF
> compilation retains all 51 original memory widths; 29 packed words convert in
> registers. Typed migration transfers six retained leaves. Native Linux runs
> separately, using the original selected record and algorithm through the
> native-only member adapter. The eBPF entry executes its admitted source graph
> and compiled runtime; there is no native fallback.

Recorded command/input/tool observations:

- `rt-owned-journal-20261012-04/stale-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-owned-journal-20261012-04/stale-ir.log.gz`: !11 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-owned-journal-20261012-04/compiler-version.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `rt-owned-journal-20261012-04/summary.json.gz`: failures=0
- `rt-owned-journal-20261012-04/v2-ir.log.gz`: !949 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-owned-journal-20261012-04/stale-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-owned-journal-20261012-04/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-owned-journal-20261012-04/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-owned-journal-20261012-04/work/compiler/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-owned-journal-20261012-04/work/stale-source.bc", "-o", "/workspaces/repository/results/rt-owned-journal-20261012-04/work/stale-idioms.bc"], "rc": 0}
- `rt-owned-journal-20261012-04/v2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-owned-journal-20261012-04/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-owned-journal-20261012-04/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-owned-journal-20261012-04/work/v2-idioms.bc", "-o", "/workspaces/repository/results/rt-owned-journal-20261012-04/work/v2-assembly.bc"], "rc": 0}
- `rt-owned-journal-20261012-04/compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-owned-journal-20261012-04/caller-ir.log.gz`: !3437 = !DILocalVariable(name: "error", scope: !3438, file: !3219, line: 21, type: !30)
- `rt-owned-journal-20261012-04/caller-ir.log.gz`: !3654 = !DIDerivedType(tag: DW_TAG_member, name: "error", scope: !3643, file: !271, line: 17, baseType: !30, size: 32, offset: 896)
- `rt-owned-journal-20261012-04/caller-ir.log.gz`: !3659 = !DILocalVariable(name: "error", scope: !3627, file: !1350, line: 11, type: !30)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 207 regular files and read 143 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-owned-journal-20261012-04/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owned-journal-20261012-04/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owned-journal-20261012-04/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owned-journal-20261012-04/compiled/export.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owned-journal-20261012-04/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owned-journal-20261012-04/compiled/transactions.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owned-journal-20261012-04/compiled/storage.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owned-journal-20261012-04/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

12 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-owned-journal-20261012-04.tar.gz.001.csv](rt-owned-journal-20261012-04.tar.gz.001.csv), [rt-owned-journal-20261012-04.tar.gz.002.csv](rt-owned-journal-20261012-04.tar.gz.002.csv), [rt-owned-journal-20261012-04.tar.gz.003.csv](rt-owned-journal-20261012-04.tar.gz.003.csv).
