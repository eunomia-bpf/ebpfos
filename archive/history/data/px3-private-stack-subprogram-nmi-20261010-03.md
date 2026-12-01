# px3-private-stack-subprogram-nmi-20261010-03

Recorded 2026-10-10 from `results/px3-private-stack-subprogram-nmi-20261010-03`. Run date 2026-10-10 (name); workstream PX3; stored allocation 2,818,048 bytes.

The existing committed analysis describes the experiment and its inputs:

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

- `px3-private-stack-subprogram-nmi-20261010-03/build.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `px3-private-stack-subprogram-nmi-20261010-03/build.log.gz`: !31 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `px3-private-stack-subprogram-nmi-20261010-03/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `px3-private-stack-subprogram-nmi-20261010-03/build.log.gz`: 00000000000002df:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-private-stack-subprogram-nmi-20261010-03/build.log.gz`: 00000000000003aa:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-private-stack-subprogram-nmi-20261010-03/measurements.csv`: rows=32
- `px3-private-stack-subprogram-nmi-20261010-03/native/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-private-stack-subprogram-nmi-20261010-03:artifact-counts`: regular_files=25
- `px3-private-stack-subprogram-nmi-20261010-03:artifact-counts`: member_bytes=2743782

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 25 regular files and read 17 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- px3-private-stack-subprogram-nmi-20261010-03/measurements.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [px3-private-stack-subprogram-nmi-20261010-03.001.csv](px3-private-stack-subprogram-nmi-20261010-03.001.csv).
