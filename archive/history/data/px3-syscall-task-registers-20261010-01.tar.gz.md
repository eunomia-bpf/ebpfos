# px3-syscall-task-registers-20261010-01.tar.gz

Recorded 2026-10-10 from `results/px3-syscall-task-registers-20261010-01.tar.gz`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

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

- `px3-syscall-task-registers-20261010-01/bpf/linux-console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-syscall-task-registers-20261010-01/bpf/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-syscall-task-registers-20261010-01/build.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !32, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `px3-syscall-task-registers-20261010-01/bpf/linux-console.log.gz`: libbpf: prog 'component': BPF program load failed: -EACCES
- `px3-syscall-task-registers-20261010-01/bpf/linux-console.log.gz`: libbpf: prog 'component': failed to load: -EACCES
- `px3-syscall-task-registers-20261010-01/bpf/linux-console.log.gz`: libbpf: failed to load object '/raw_cast.o'
- `px3-syscall-task-registers-20261010-01/native/guest-logs.tar.gz:kernel.log`: [    0.494617] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px3-syscall-task-registers-20261010-01/native/guest-logs.tar.gz:kernel.log`: [    0.497136] busybox (72) used greatest stack depth: 13848 bytes left
- `px3-syscall-task-registers-20261010-01/native/guest-logs.tar.gz:kernel.log`: [    0.505492] busybox (76) used greatest stack depth: 13840 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 36 regular files and read 23 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- px3-syscall-task-registers-20261010-01/measurements.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [px3-syscall-task-registers-20261010-01.tar.gz.001.csv](px3-syscall-task-registers-20261010-01.tar.gz.001.csv), [px3-syscall-task-registers-20261010-01.tar.gz.002.csv](px3-syscall-task-registers-20261010-01.tar.gz.002.csv).
