# rt-storage-unpinned-20261013-02.tar.gz

Recorded 2026-10-10 from `results/rt-storage-unpinned-20261013-02.tar.gz`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/owned-storage-analysis.md](../../archive/experiments/rt-component-runtime/owned-storage-analysis.md):

> The no-reference control closes
> the current entry after a real completed accounting update, removes its journal
> and program descriptor, and closes every component bootstrap object. The map ID
> eventually disappears in both guests. A fresh compiled version creates a new
> map with the initial counters 101/19 rather than the completed counters. The
> native oracle's original x86 Linux body retains its private source object.

Recorded command/input/tool observations:

- `rt-storage-unpinned-20261013-02/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !633, globals: !4363, splitDebugInlining: false, nameTableKind: None)
- `rt-storage-unpinned-20261013-02/entry2-ir.log.gz`: !4386 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-storage-unpinned-20261013-02/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !633, globals: !4363, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-storage-unpinned-20261013-02/entry2-ir.log.gz`: !77 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-storage-unpinned-20261013-02/entry2-ir.log.gz`: !78 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-storage-unpinned-20261013-02/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-02/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-storage-unpinned-20261013-02/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-storage-unpinned-20261013-02/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-storage-unpinned-20261013-02/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinn
- `rt-storage-unpinned-20261013-02/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinn
- `rt-storage-unpinned-20261013-02/native/child-11-verifier.log.gz`: processed 115 insns (limit 1000000) max_states_per_insn 0 total_states 9 peak_states 9 mark_read 0
- `rt-storage-unpinned-20261013-02/native/child-7-verifier.log.gz`: stack depth 24+0+0
- `rt-storage-unpinned-20261013-02/native/child-7-verifier.log.gz`: processed 103 insns (limit 1000000) max_states_per_insn 0 total_states 9 peak_states 9 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 212 regular files and read 149 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-storage-unpinned-20261013-02/compiled/storage-meta.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-storage-unpinned-20261013-02/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-storage-unpinned-20261013-02/compiled/policy.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-storage-unpinned-20261013-02/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-storage-unpinned-20261013-02/compiled/inflight.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-storage-unpinned-20261013-02/compiled/storage-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-storage-unpinned-20261013-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-storage-unpinned-20261013-02/compiled/effect-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

27 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-storage-unpinned-20261013-02.tar.gz.001.csv](rt-storage-unpinned-20261013-02.tar.gz.001.csv), [rt-storage-unpinned-20261013-02.tar.gz.002.csv](rt-storage-unpinned-20261013-02.tar.gz.002.csv), [rt-storage-unpinned-20261013-02.tar.gz.003.csv](rt-storage-unpinned-20261013-02.tar.gz.003.csv).
