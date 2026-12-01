# px3-syscall-task-registers-20261010-01

Recorded 2026-10-10 from `results/px3-syscall-task-registers-20261010-01`. Run date 2026-10-10 (name); workstream PX3; stored allocation 2,547,712 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/syscall-task-registers/README.md](../../../experiments/proto/archive/native-abi/syscall-task-registers/README.md):

> Result: `results/px3-syscall-task-registers-20261010-01/` completes **192 actual
> syscall-entry observations**—64 native and 64 through each BPF interface—with
> zero argument, return-state, metadata or syscall-result errors. The helper reader matches the independently supplied entry-frame pointer;
> the BTF reader uses that typed entry pointer directly. Its `same_frame` field
> compares two reads of its own entry argument, not an independent task getter. Every sampled user CS/SS has
> privilege level 3 and saved flags have IF set; IP/SP/flags exactly match the
> assembly's expected values. `orig_ax=186`; saved AX is **-ENOSYS (-38)** at
> entry, while the completed syscall returns the actual thread ID.

Recorded command/input/tool observations:

- `px3-syscall-task-registers-20261010-01/build.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !32, splitDebugInlining: false, nameTableKind: None)
- `px3-syscall-task-registers-20261010-01/build.log.gz`: !94 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `px3-syscall-task-registers-20261010-01/build.log.gz`: !79 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `px3-syscall-task-registers-20261010-01/build.log.gz`: 00000000000002e0:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-syscall-task-registers-20261010-01/native-disassembly.log.gz`: 00000000000002e0:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-syscall-task-registers-20261010-01/measurements.csv`: rows=209
- `px3-syscall-task-registers-20261010-01/native/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-syscall-task-registers-20261010-01:artifact-counts`: regular_files=29
- `px3-syscall-task-registers-20261010-01:artifact-counts`: member_bytes=2467843

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 29 regular files and read 16 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- px3-syscall-task-registers-20261010-01/measurements.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [px3-syscall-task-registers-20261010-01.001.csv](px3-syscall-task-registers-20261010-01.001.csv).
