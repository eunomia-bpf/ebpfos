# sch-core-descriptor-20261016-01

Recorded 2026-10-10 from `results/sch-core-descriptor-20261016-01`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sch-file-link/core-descriptor-20261016/analysis.md](../../archive/experiments/sch-file-link/core-descriptor-20261016/analysis.md):

> Raw: `results/sch-core-descriptor-20261016-01/`. Replay all226 compiled,
> unresolved core originals from WK062409's retained units through RT's committed
> typed-producer descriptor repair, the existing late NULL/global-word passes,
> checked native imports and normal entry preparation. This is a scoped replay,
> not a new whole-image batch or an isolated compiler-delta measurement.
> Thirty-one emit;20 refuse normal loading and11 bind. The new originals are
> schedule, schedule_idle, preempt_schedule_irq, rt_mutex_schedule,
> rt_mutex_pre_schedule, rt_mutex_post_schedule, io_schedule,
> io_schedule_timeout, io_schedule_prepare, io_schedule_finish and
> __trace_set_current_state. The entry path remains one direct five-byte JMP.

Recorded command/input/tool observations:

- `sch-core-descriptor-20261016-01/kvm/failure/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `sch-core-descriptor-20261016-01/kvm/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `sch-core-descriptor-20261016-01/kvm-rt-baseline/failure/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `sch-core-descriptor-20261016-01/prepared/3585/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":8,"functions":[{"arguments":3,"checked_loop_branches":0,"function":"trace_event_raw_event_sched_migrate_task","helper_calls":0,"internal_callees":["__ebpfos_read_32_a16","__ebpfos_read_32_a4","__ebpfos_read_32_a4_volatile","__ebpfos_read_8_a1"],"internal_direct_calls":4,"machine_calls":4,"native_direct_calls":5,"unresolved_calls":0},{"arguments":1,"checked_loop_branches":0,"function":"__ebpfos_read_8_a1","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":1,"native_direct_calls":0,"unresolved_calls":0},{"arguments":1,"checked_loop_branche
- `sch-core-descriptor-20261016-01/prepared/3551/component/bindings-0.log.gz`: {"binding_failures":[],"dependency_failures":[],"descriptor_calls":6,"functions":[{"arguments":3,"checked_loop_branches":0,"function":"trace_raw_output_sched_process_exit","helper_calls":0,"internal_callees":["__ebpfos_read_32_a4","__ebpfos_read_8_a4"],"internal_direct_calls":3,"machine_calls":4,"native_direct_calls":4,"unresolved_calls":0},{"arguments":1,"checked_loop_branches":0,"function":"__ebpfos_read_32_a4","helper_calls":0,"internal_callees":[],"internal_direct_calls":0,"machine_calls":1,"native_direct_calls":0,"unresolved_calls":0},{"arguments":1,"checked_loop_branches":0,"function":"__ebpfos_read_8_a4","helper_calls":0,"int
- `sch-core-descriptor-20261016-01/current-functions.json.gz`: [0].status=emitted
- `sch-core-descriptor-20261016-01/current-functions.json.gz`: [0].site.status=prepared
- `sch-core-descriptor-20261016-01/current-functions.json.gz`: [1].status=emitted
- `sch-core-descriptor-20261016-01/kvm-rt-baseline/native/summary.json.gz`: cold_failures=0
- `sch-core-descriptor-20261016-01/kvm-rt-baseline/native/summary.json.gz`: errors=0
- `sch-core-descriptor-20261016-01/kvm-rt-baseline/native/summary.json.gz`: injected_failure=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 11,297 regular files and read 7,187 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sch-core-descriptor-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-core-descriptor-20261016-01/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-core-descriptor-20261016-01/kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-core-descriptor-20261016-01/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-core-descriptor-20261016-01/kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-core-descriptor-20261016-01/kvm/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-core-descriptor-20261016-01/kvm-rt-baseline/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-core-descriptor-20261016-01/kvm-rt-baseline/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

15 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [sch-core-descriptor-20261016-01.001.csv](sch-core-descriptor-20261016-01.001.csv), [sch-core-descriptor-20261016-01.002.csv](sch-core-descriptor-20261016-01.002.csv), [sch-core-descriptor-20261016-01.003.csv](sch-core-descriptor-20261016-01.003.csv), [sch-core-descriptor-20261016-01.004.csv](sch-core-descriptor-20261016-01.004.csv), [sch-core-descriptor-20261016-01.005.csv](sch-core-descriptor-20261016-01.005.csv), [sch-core-descriptor-20261016-01.006.csv](sch-core-descriptor-20261016-01.006.csv), [sch-core-descriptor-20261016-01.007.csv](sch-core-descriptor-20261016-01.007.csv), [sch-core-descriptor-20261016-01.008.csv](sch-core-descriptor-20261016-01.008.csv), [sch-core-descriptor-20261016-01.009.csv](sch-core-descriptor-20261016-01.009.csv), [sch-core-descriptor-20261016-01.010.csv](sch-core-descriptor-20261016-01.010.csv), [sch-core-descriptor-20261016-01.011.csv](sch-core-descriptor-20261016-01.011.csv), [sch-core-descriptor-20261016-01.012.csv](sch-core-descriptor-20261016-01.012.csv), [sch-core-descriptor-20261016-01.013.csv](sch-core-descriptor-20261016-01.013.csv), [sch-core-descriptor-20261016-01.014.csv](sch-core-descriptor-20261016-01.014.csv), [sch-core-descriptor-20261016-01.015.csv](sch-core-descriptor-20261016-01.015.csv), [sch-core-descriptor-20261016-01.016.csv](sch-core-descriptor-20261016-01.016.csv), [sch-core-descriptor-20261016-01.017.csv](sch-core-descriptor-20261016-01.017.csv), [sch-core-descriptor-20261016-01.018.csv](sch-core-descriptor-20261016-01.018.csv), [sch-core-descriptor-20261016-01.019.csv](sch-core-descriptor-20261016-01.019.csv).
