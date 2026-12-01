# px3-stack-barrier-20261010-04

Recorded 2026-10-10 from `results/px3-stack-barrier-20261010-04`. Run date 2026-10-10 (name); workstream PX3; stored allocation 155,648 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/lessons/bpf-stack-index-or-selection.md](../../../docs/lessons/bpf-stack-index-or-selection.md):

> On 2026-10-10 7cf8d5b0, an initial stack-barrier prototype
> control used a volatile eight-byte stack array and `index = len & 7`, intending
> to compare that index before and after atomic OR-by-zero. The no-atomic
> baseline itself rejected in KVM: Clang 18.1.3 BPF v3 emitted `r2 = r10`,
> `r2 += -8`, then `r2 |= r1`. The stock verifier reported
> `R2 bitwise operator |= on pointer prohibited`. Raw diagnostics are in
> `results/px3-stack-barrier-20261010-04/native/guest-logs.tar.gz` and compressed
> BPF disassembly alongside it. This attempt stopped before measurement.

Recorded command/input/tool observations:

- `px3-stack-barrier-20261010-04/build.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `px3-stack-barrier-20261010-04/build.log.gz`: !15 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `px3-stack-barrier-20261010-04/build.log.gz`: !19 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `px3-stack-barrier-20261010-04/build.log.gz`: 000000000000006d:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-stack-barrier-20261010-04/build.log.gz`: 00000000000000d8:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-stack-barrier-20261010-04/build.log.gz`: 00000000000001d9:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-stack-barrier-20261010-04/native/linux-summary.txt.gz`: PX3_EXIT=1
- `px3-stack-barrier-20261010-04:artifact-counts`: regular_files=17
- `px3-stack-barrier-20261010-04:artifact-counts`: member_bytes=101762

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 17 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px3-stack-barrier-20261010-04.001.csv](px3-stack-barrier-20261010-04.001.csv).
