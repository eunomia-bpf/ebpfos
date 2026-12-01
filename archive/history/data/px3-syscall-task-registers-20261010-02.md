# px3-syscall-task-registers-20261010-02

Recorded 2026-10-10 from `results/px3-syscall-task-registers-20261010-02`. Run date 2026-10-10 (name); workstream PX3; stored allocation 2,478,080 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/syscall-task-registers/README.md](../../../experiments/proto/archive/native-abi/syscall-task-registers/README.md):

> `results/px3-syscall-task-registers-20261010-02/` is a separate **load-only KVM
> inspection**: the same five verdicts and two sizes recur; no entry samples are
> executed. It saves exact public bytecode and JIT bytes. Both public dumps report
> 19 ordinary loads and zero probe-mode loads, but helper-based JIT text has
> **13 unsigned address-range checks**, one before each register-field load;
> the BTF-entry reader has zero. Stock dump code normalizes unsigned probe modes.
> The JIT difference also includes the task/register acquisition instructions;
> 539 extra bytes are not an isolated price for the checks or a cycle result.

Recorded command/input/tool observations:

- `px3-syscall-task-registers-20261010-02/build.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !32, splitDebugInlining: false, nameTableKind: None)
- `px3-syscall-task-registers-20261010-02/build.log.gz`: !94 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `px3-syscall-task-registers-20261010-02/build.log.gz`: !79 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `px3-syscall-task-registers-20261010-02/build.log.gz`: 00000000000002e0:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-syscall-task-registers-20261010-02/native-disassembly.log.gz`: 00000000000002e0:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-syscall-task-registers-20261010-02/measurements.csv`: rows=19
- `px3-syscall-task-registers-20261010-02/build.log.gz`: 0000000000000000 <_binary__workspaces_repository_results_px3_syscall_task_registers_20261010_02_build_qq0l71_7_jit_bin_start>:
- `px3-syscall-task-registers-20261010-02/bpf/typed_task-jit-disassembly.log.gz`: 31a: e9 ed 01 7c f8               	jmp	0xfffffffff87c050c <_binary__workspaces_repository_results_px3_syscall_task_registers_20261010_02_build_qq0l71_7_jit_bin_end+0xfffffffff87c01ed>
- `px3-syscall-task-registers-20261010-02:artifact-counts`: regular_files=31
- `px3-syscall-task-registers-20261010-02:artifact-counts`: member_bytes=2392035

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 31 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- px3-syscall-task-registers-20261010-02/measurements.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [px3-syscall-task-registers-20261010-02.001.csv](px3-syscall-task-registers-20261010-02.001.csv).
