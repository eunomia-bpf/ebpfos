# rt-owned-storage-20261013-03.tar.gz

Recorded 2026-10-10 from `results/rt-owned-storage-20261013-03.tar.gz`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/owned-storage-analysis.md](../../archive/experiments/rt-component-runtime/owned-storage-analysis.md):

> Successful run 03 executes native
> then compiled in separate four-CPU/1-GB KVM guests. Both use the existing
> fixture-free L1 Linux 7.1.8 / Clang-LLD 18.1.3 image in place, SHA256
> `1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
> The retained runtime compiler stages and original accounting providers are
> restored without a canonical IR, BTF or image copy. This is the earlier RT image,
> not the latest native-set registration image. Context
> records the actual compiler and image.

Recorded command/input/tool observations:

- `rt-owned-storage-20261013-03/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !633, globals: !4363, splitDebugInlining: false, nameTableKind: None)
- `rt-owned-storage-20261013-03/entry2-ir.log.gz`: !4386 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-owned-storage-20261013-03/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !633, globals: !4363, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-owned-storage-20261013-03/entry2-ir.log.gz`: !77 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-owned-storage-20261013-03/entry2-ir.log.gz`: !78 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-owned-storage-20261013-03/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-owned-storage-20261013-03/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-owned-storage-20261013-03/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-owned-storage-20261013-03/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-owned-storage-20261013-03/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-owned-storage-20261013-03/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-owned-storage-20261013-03/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-owned-storage-20261013-03/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-owned-storage-20261013-03/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-owned-storage-20261013-03/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-owned-storage-20261013-03/wor
- `rt-owned-storage-20261013-03/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-owned-storage-20261013-03/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-owned-storage-20261013-03/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-owned-storage-20261013-03/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-owned-storage-20261013-03/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-owned-storage-20261013-03/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-owned-storage-20261013-03/wor
- `rt-owned-storage-20261013-03/native/child-11-verifier.log.gz`: processed 115 insns (limit 1000000) max_states_per_insn 0 total_states 9 peak_states 9 mark_read 0
- `rt-owned-storage-20261013-03/native/child-7-verifier.log.gz`: stack depth 24+0+0
- `rt-owned-storage-20261013-03/native/child-7-verifier.log.gz`: processed 103 insns (limit 1000000) max_states_per_insn 0 total_states 9 peak_states 9 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 211 regular files and read 148 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-owned-storage-20261013-03/compiled/storage-meta.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owned-storage-20261013-03/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owned-storage-20261013-03/compiled/policy.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owned-storage-20261013-03/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owned-storage-20261013-03/compiled/inflight.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owned-storage-20261013-03/compiled/storage-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owned-storage-20261013-03/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owned-storage-20261013-03/compiled/effect-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

27 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-owned-storage-20261013-03.tar.gz.001.csv](rt-owned-storage-20261013-03.tar.gz.001.csv), [rt-owned-storage-20261013-03.tar.gz.002.csv](rt-owned-storage-20261013-03.tar.gz.002.csv), [rt-owned-storage-20261013-03.tar.gz.003.csv](rt-owned-storage-20261013-03.tar.gz.003.csv).
