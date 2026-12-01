# px3-bootstrap-before-scheduler-20261010-05

Recorded 2026-10-10 from `results/px3-bootstrap-before-scheduler-20261010-05`. Run date 2026-10-10 (name); workstream PX3; stored allocation 1,835,008 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/bootstrap-before-scheduler/README.md](../../../experiments/proto/archive/native-abi/bootstrap-before-scheduler/README.md):

> | Raw directory | Analysis |
> |---|---|
> | `results/px3-bootstrap-before-scheduler-20261010-01/` | Host build fails: the carrier declaration appeared below `start_kernel()`, so the early calls had no visible declaration. No KVM execution. |
> | `results/px3-bootstrap-before-scheduler-20261010-02/` | Host build fails: the moved declaration preceded headers defining `__init`. No KVM execution. |
> | `results/px3-bootstrap-before-scheduler-20261010-03/` | Modified-file compilation fails: carrier omitted the header defining `BPF_LOG_LEVEL1`. No KVM execution. |
> | `results/px3-bootstrap-before-scheduler-20261010-04/` | Native image `7.1.8-px3-boot-early #1`; four actual KVM boots after memory/poking/scheduler/RCU setup all fault at the initial verifier clock read. No program executes. |
> | `results/px3-bootstrap-before-scheduler-20261010-05/` | Follow-up native build fails in `kernel/sysctl.o`: malformed BPF header macro expansion, then Clang frontend abort (exit 134) during concurrent live-source edits. Compressed compiler reproducer retained; no KVM execution. |
> | `results/px3-bootstrap-before-scheduler-20261010-06/` | Native image `7.1.8-px3-boot-early #2`; three actual KVM boots: before timekeeping faults, after timekeeping and after IRQ enable execute and finish boot. Includes small pinned source snapshots. |

Recorded command/input/tool observations:

- `px3-bootstrap-before-scheduler-20261010-05/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `px3-bootstrap-before-scheduler-20261010-05/build.log.gz`: 0.	Program arguments: clang-18 -Wp,-MMD,kernel/.sysctl.o.d -nostdinc -I/workspaces/repository/.build/px3-bootstrap-before-scheduler-20261010-01/source/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/.build/px3-bootstrap-before-scheduler-20261010-01/source/include -I./include -I/workspaces/repository/.build/px3-bootstrap-before-scheduler-20261010-01/source/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/.build/px3-bootstrap-before-scheduler-20261010-01/source/include/uapi -I./i

Observed results (source statements, including failed attempts):

- `px3-bootstrap-before-scheduler-20261010-05/build.log.gz`: /workspaces/repository/.build/px3-bootstrap-before-scheduler-20261010-01/source/include/linux/bpf.h:321:12: error: invalid suffix '	};' on integer constant
- `px3-bootstrap-before-scheduler-20261010-05/build.log.gz`: /workspaces/repository/.build/px3-bootstrap-before-scheduler-20261010-01/source/include/linux/bpf.h:321:7: error: flexible array member 'name' with type 'char[]' is not at the end of struct
- `px3-bootstrap-before-scheduler-20261010-05/build.log.gz`: @@ -7115,7 +7115,7 @@ enum bpf_struct_walk_result {
- `px3-bootstrap-before-scheduler-20261010-05/build.log.gz`: make: *** [Makefile:248: __sub-make] Error 2
- `px3-bootstrap-before-scheduler-20261010-05:artifact-counts`: regular_files=15
- `px3-bootstrap-before-scheduler-20261010-05:artifact-counts`: member_bytes=1780691

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 15 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-bootstrap-before-scheduler-20261010-05.001.csv](px3-bootstrap-before-scheduler-20261010-05.001.csv).
