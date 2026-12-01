# px3-private-stack-entry-20261010-03

Recorded 2026-10-10 from `results/px3-private-stack-entry-20261010-03`. Run date 2026-10-10 (name); workstream PX3; stored allocation 172,032 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/lessons/entry-kind-spill-accounting.md](../../../docs/lessons/entry-kind-spill-accounting.md):

> On 2026-10-10
> c5596337
> retained run `results/px3-private-stack-entry-20261010-03/`, whose initial
> accounting assumed a deliberately invalid private-stack caller would
> preserve its entry-kind label. In corrected run `-04`, native counters
> outside BPF storage recorded 100,000 actual task attempts and 2,119 actual
> timer attempts. The program instead reported 97,885 task calls and 4,234
> timer calls, with 2,115 value errors in the timer bucket and none in the
> task bucket. Exact JIT disassembly locates the saved entry kind at `r9-80`;
> 2,109 measured timer interruptions hit the task's live-value loop.

Recorded command/input/tool observations:

- `px3-private-stack-entry-20261010-03/build.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `px3-private-stack-entry-20261010-03/build.log.gz`: !28 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `px3-private-stack-entry-20261010-03/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `px3-private-stack-entry-20261010-03/build.log.gz`: 0000000000000192:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-private-stack-entry-20261010-03/build.log.gz`: 000000000000025e:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-private-stack-entry-20261010-03/native-disassembly.log.gz`: 0000000000000192:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-private-stack-entry-20261010-03/native/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-private-stack-entry-20261010-03:artifact-counts`: regular_files=15
- `px3-private-stack-entry-20261010-03:artifact-counts`: member_bytes=119078

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 15 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px3-private-stack-entry-20261010-03.001.csv](px3-private-stack-entry-20261010-03.001.csv).
