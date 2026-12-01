# px3-private-stack-entry-20261010-02

Recorded 2026-10-10 from `results/px3-private-stack-entry-20261010-02`. Run date 2026-10-10 (name); workstream PX3; stored allocation 135,168 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/lessons/px2-verifier-log-capacity.md](../../../docs/lessons/px2-verifier-log-capacity.md):

> The later private-stack entry prototype
> reproduced this at much smaller proof work: a 99-instruction entry finished
> 1,181 processed instructions but returned `ENOSPC` with a 1-MiB level-2
> buffer. Run `results/px3-private-stack-entry-20261010-02/` retains the saturated
> failure. An 8-MiB diagnostic buffer admitted unchanged bytecode and retained
> 1,065,384-byte logs for both loaded instances in run `-04`. Only buffer
> capacity changed; no instruction/state budget was raised. The earlier failure
> is not classified as a deterministic program rejection.

Recorded command/input/tool observations:

- `px3-private-stack-entry-20261010-02/build.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `px3-private-stack-entry-20261010-02/build.log.gz`: !28 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `px3-private-stack-entry-20261010-02/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `px3-private-stack-entry-20261010-02/build.log.gz`: 0000000000000192:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-private-stack-entry-20261010-02/build.log.gz`: 000000000000025e:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-private-stack-entry-20261010-02/native-disassembly.log.gz`: 0000000000000192:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-private-stack-entry-20261010-02/native/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-private-stack-entry-20261010-02:artifact-counts`: regular_files=13
- `px3-private-stack-entry-20261010-02:artifact-counts`: member_bytes=88358

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 13 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px3-private-stack-entry-20261010-02.001.csv](px3-private-stack-entry-20261010-02.001.csv).
