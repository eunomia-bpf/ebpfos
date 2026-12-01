# px3-private-stack-nmi-20261010-03.tar.gz

Recorded 2026-10-10 from `results/px3-private-stack-nmi-20261010-03.tar.gz`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/private-stack-nmi/README.md](../../../experiments/proto/archive/native-abi/private-stack-nmi/README.md):

> Setup: separate native and compiled Linux KVM guests have four vCPUs; the
> carrier runs on CPU 0 with task IRQs disabled, preemption disabled and RCU
> protection. A small module supplies task/NMI raw tracepoints and a non-sleeping,
> argument-free test kfunc. The outer function initializes sixteen volatile
> 64-bit stack words, calls that kfunc to send a CPU-addressed APIC NMI to
> itself, then checks the words. The real NMI handler attempts the inner entry
> with another seed, checks context preservation and acknowledges completion.
> The kfunc waits with a finite spin limit, so delivery occurs with the outer
> words live. Inner calls do not request another NMI. Each case makes 256
> outer calls. No entry guard is bypassed and no product code changes.
>
> Result: final run `results/px3-private-stack-nmi-20261010-03/` delivers
> **768 NMIs**. All native NMI handlers run in NMI context with IRQs disabled;
> all task and NMI boundaries preserve measured IRQ/preemption/RCU state.
>
> | Entry case | Task calls | Delivered NMIs | Compiled/native NMI body calls | Recursion misses | Value errors |
> |---|---:|---:|---:|---:|---:|
> | Native call-local storage | 256 | 256 | 256 | 0 | 0 |
> | Same compiled program at both entries | 256 | 256 | 0 | 256 | 0 |
> | Separate compiled instances | 256 | 256 | 256 | 0 | 0 |

Recorded command/input/tool observations:

- `px3-private-stack-nmi-20261010-03/bpf/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-private-stack-nmi-20261010-03/bpf/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-private-stack-nmi-20261010-03/build.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `px3-private-stack-nmi-20261010-03/bpf/linux-summary.txt.gz`: PX3_NMI_DONE implementation=bpf failures=0
- `px3-private-stack-nmi-20261010-03/build.log.gz`: 0000000000000298:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-private-stack-nmi-20261010-03/bpf/jit0-disassembly.log.gz`: 0000000000000000 <_binary__workspaces_repository_results_px3_private_stack_nmi_20261010_03_build_v610e5ld_jit_bin_start>:
- `px3-private-stack-nmi-20261010-03/bpf/jit0-disassembly.log.gz`: 15d: 75 09                        	jne	0x168 <_binary__workspaces_repository_results_px3_private_stack_nmi_20261010_03_build_v610e5ld_jit_bin_start+0x168>
- `px3-private-stack-nmi-20261010-03/bpf/jit0-disassembly.log.gz`: 161: e8 8e 69 2f 00               	callq	0x2f6af4 <_binary__workspaces_repository_results_px3_private_stack_nmi_20261010_03_build_v610e5ld_jit_bin_end+0x2f66af>
- `px3-private-stack-nmi-20261010-03/native/guest-logs.tar.gz:kernel.log`: [    1.260225] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px3-private-stack-nmi-20261010-03/native/guest-logs.tar.gz:kernel.log`: [    1.275095] busybox (68) used greatest stack depth: 13848 bytes left
- `px3-private-stack-nmi-20261010-03/native/guest-logs.tar.gz:kernel.log`: [    1.283480] busybox (70) used greatest stack depth: 13808 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 28 regular files and read 21 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- px3-private-stack-nmi-20261010-03/measurements.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [px3-private-stack-nmi-20261010-03.tar.gz.001.csv](px3-private-stack-nmi-20261010-03.tar.gz.001.csv).
