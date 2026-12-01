# px1-delayed-work-retirement-20261010b

Recorded 2026-10-10 from `results/px1-delayed-work-retirement-20261010b`. Run date 2026-10-10 (name); workstream PX1; stored allocation 45,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/runtime/delayed-work-retirement/README.md](../../../experiments/proto/archive/runtime/delayed-work-retirement/README.md):

> Analysis of both runs, final CSV,
> initial CSV,
> lesson.
> Raw: `results/px1-delayed-work-retirement-20261010a/`
> and `results/px1-delayed-work-retirement-20261010b/`,
> retained compressed and untracked. Run b removes a too-strict assertion about
> whether delayed flush waited; it repeats the measurement with the published
> source. The existing image was read in place; temporary builds were removed.

Recorded command/input/tool observations:

- `px1-delayed-work-retirement-20261010b/console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-delayed-work-retirement-20261010b/summary.txt`: [    1.765109] PX1_ROW index=0 policy=0 tag=1737031680 delay_jiffies=500 expiry_jiffies=4294668653 before_jiffies=4294668153 after_jiffies=4294668153 pending_before=1 timer_before=1 api_rc=-1 api_ns=730 pending_after=1 timer_after=1 entries_after=0 active_after=0 observed=1 seen_tag=1737031680 callback_delay_ns=502932720 callback_vs_expiry_ticks=3 observe_ns=503173580 cleanup_rc=0 final_entries=1 final_pending=0 final_timer=0 final_active=0 destroy_ns=52780
- `px1-delayed-work-retirement-20261010b/summary.txt`: [    2.284645] PX1_ROW index=1 policy=0 tag=1737031681 delay_jiffies=500 expiry_jiffies=4294669173 before_jiffies=4294668673 after_jiffies=4294668673 pending_before=1 timer_before=1 api_rc=-1 api_ns=390 pending_after=1 timer_after=1 entries_after=0 active_after=0 observed=1 seen_tag=1737031681 callback_delay_ns=502349320 callback_vs_expiry_ticks=3 observe_ns=502477320 cleanup_rc=0 final_entries=1 final_pending=0 final_timer=0 final_active=0 destroy_ns=24870
- `px1-delayed-work-retirement-20261010b/summary.txt`: [    2.796879] PX1_ROW index=2 policy=0 tag=1737031682 delay_jiffies=500 expiry_jiffies=4294669687 before_jiffies=4294669187 after_jiffies=4294669187 pending_before=1 timer_before=1 api_rc=-1 api_ns=270 pending_after=1 timer_after=1 entries_after=0 active_after=0 observed=1 seen_tag=1737031682 callback_delay_ns=501174519 callback_vs_expiry_ticks=1 observe_ns=501409999 cleanup_rc=0 final_entries=1 final_pending=0 final_timer=0 final_active=0 destroy_ns=42160
- `px1-delayed-work-retirement-20261010b/console.log.gz`: [   11.703168] busybox (71) used greatest stack depth: 13800 bytes left
- `px1-delayed-work-retirement-20261010b:artifact-counts`: regular_files=6
- `px1-delayed-work-retirement-20261010b:artifact-counts`: member_bytes=22901

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-delayed-work-retirement-20261010b.001.csv](px1-delayed-work-retirement-20261010b.001.csv).
