# px3-private-stack-subprogram-nmi-20261010-03.tar.gz

Recorded 2026-10-10 from `results/px3-private-stack-subprogram-nmi-20261010-03.tar.gz`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/private-stack-subprogram-nmi/README.md](../../../experiments/proto/archive/native-abi/private-stack-subprogram-nmi/README.md):

> Setup: separate native and compiled Linux KVM guests have four vCPUs. A
> module invokes a CPU-0 task tracepoint with IRQs and preemption disabled under
> RCU protection. Caller and noinline callee each initialize sixteen volatile
> 64-bit words. The caller passes its array pointer to the callee. The callee
> requests a CPU-addressed APIC NMI through a non-sleeping test kfunc while both
> arrays are live. The NMI handler invokes the second tracepoint with another
> seed; inner callees request no further NMI. Each callee checks its own words
> and the caller's words; each caller rechecks its words after return. Each
> case makes 256 task calls. The separate native guest runs equivalent C
> functions. Entry guards and verifier limits are unchanged.
>
> Result: `results/px3-private-stack-subprogram-nmi-20261010-03/` passes,
> delivering **768 actual NMIs** across these cases:
>
> | Case | Task caller/callee calls | NMI caller/callee calls | Recursion misses | Local or caller-pointer errors |
> |---|---:|---:|---:|---:|
> | Native call-local storage | 256 / 256 | 256 / 256 | 0 | 0 |
> | Same compiled instance at both entries | 256 / 256 | 0 / 0 | 256 | 0 |
> | Independent compiled instances | 256 / 256 | 256 / 256 | 0 | 0 |

Recorded command/input/tool observations:

- `px3-private-stack-subprogram-nmi-20261010-03/bpf/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-private-stack-subprogram-nmi-20261010-03/bpf/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-private-stack-subprogram-nmi-20261010-03/build.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `px3-private-stack-subprogram-nmi-20261010-03/bpf/linux-summary.txt.gz`: PX3_SUBNMI_DONE implementation=bpf failures=0
- `px3-private-stack-subprogram-nmi-20261010-03/build.log.gz`: 00000000000002df:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-private-stack-subprogram-nmi-20261010-03/bpf/jit0-disassembly.log.gz`: 0000000000000000 <_binary__workspaces_repository_results_px3_private_stack_subprogram_nmi_20261010_03_build_inmqjkw5_jit_bin_start>:
- `px3-private-stack-subprogram-nmi-20261010-03/bpf/jit0-disassembly.log.gz`: 146: e8 e9 02 00 00               	callq	0x434 <_binary__workspaces_repository_results_px3_private_stack_subprogram_nmi_20261010_03_build_inmqjkw5_jit_bin_start+0x434>
- `px3-private-stack-subprogram-nmi-20261010-03/bpf/jit0-disassembly.log.gz`: 170: 75 02                        	jne	0x174 <_binary__workspaces_repository_results_px3_private_stack_subprogram_nmi_20261010_03_build_inmqjkw5_jit_bin_start+0x174>
- `px3-private-stack-subprogram-nmi-20261010-03/native/guest-logs.tar.gz:kernel.log`: [    2.365648] busybox (69) used greatest stack depth: 13848 bytes left
- `px3-private-stack-subprogram-nmi-20261010-03/native/guest-logs.tar.gz:kernel.log`: [    2.387995] busybox (71) used greatest stack depth: 13840 bytes left
- `px3-private-stack-subprogram-nmi-20261010-03/native/guest-logs.tar.gz:kernel.log`: [    2.662228] busybox (74) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 31 regular files and read 23 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- px3-private-stack-subprogram-nmi-20261010-03/measurements.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [px3-private-stack-subprogram-nmi-20261010-03.tar.gz.001.csv](px3-private-stack-subprogram-nmi-20261010-03.tar.gz.001.csv).
