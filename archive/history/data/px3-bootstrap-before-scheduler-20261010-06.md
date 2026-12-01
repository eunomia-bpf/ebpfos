# px3-bootstrap-before-scheduler-20261010-06

Recorded 2026-10-10 from `results/px3-bootstrap-before-scheduler-20261010-06`. Run date 2026-10-10 (name); workstream PX3; stored allocation 1,998,848 bytes.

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

- `px3-bootstrap-before-scheduler-20261010-06/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `px3-bootstrap-before-scheduler-20261010-06/before_timekeeping/linux-console.log.gz`: Linux version 7.1.8-px3-boot-early (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sat Oct 10 08:07:36 UTC 2026
- `px3-bootstrap-before-scheduler-20261010-06/after_timekeeping/linux-console.log.gz`: Linux version 7.1.8-px3-boot-early (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sat Oct 10 08:07:36 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-bootstrap-before-scheduler-20261010-06/after_timekeeping/linux-console.log.gz`: calibrate_delay_direct() failed to get a good estimate for loops_per_jiffy.
- `px3-bootstrap-before-scheduler-20261010-06/after_irqs/linux-console.log.gz`: calibrate_delay_direct() failed to get a good estimate for loops_per_jiffy.
- `px3-bootstrap-before-scheduler-20261010-06/build.log.gz`: @@ -7115,7 +7116,7 @@ enum bpf_struct_walk_result {
- `px3-bootstrap-before-scheduler-20261010-06/before_timekeeping/linux-console.log.gz`: Kernel panic - not syncing: Attempted to kill the idle task!
- `px3-bootstrap-before-scheduler-20261010-06/before_timekeeping/linux-summary.txt.gz`: PX3_EARLY_BEGIN stage=before_timekeeping pid=0 online=1 irq_disabled=1 slab=1 preempt=1 gfp=33551167
- `px3-bootstrap-before-scheduler-20261010-06/after_irqs/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-bootstrap-before-scheduler-20261010-06:artifact-counts`: regular_files=25
- `px3-bootstrap-before-scheduler-20261010-06:artifact-counts`: member_bytes=1894050

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 25 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-bootstrap-before-scheduler-20261010-06.001.csv](px3-bootstrap-before-scheduler-20261010-06.001.csv).
