# px1-timer-rebind-20261010b.tar.gz

Recorded 2026-10-10 from `results/px1-timer-rebind-20261010b.tar.gz`. Run date 2026-10-10 (name); lane PX1; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/lessons/px1-timer-release-progress.md](../../../docs/lessons/px1-timer-release-progress.md):

> The timer-rebinding prototype held a callback until another CPU released it
> after `msleep(10)`. That helper sometimes did not release before the callback's
> 250 ms watchdog. Raw failures and load errors remain in
> `results/px1-timer-rebind-20261010b/` and `20261010c/`.

Recorded command/input/tool observations:

- `px1-timer-rebind-20261010b/console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-timer-rebind-20261010b/summary.txt`: [    1.279372] PX1_REBIND index=0 reload=1 old_first=1 old_last=2 future_first=2 future_last=2 timer_cpu=0 publish_ns=180 grace_ns=15033990 held_ns=11038010 active_after_grace=0 error=0
- `px1-timer-rebind-20261010b/summary.txt`: [    1.307390] PX1_REBIND index=1 reload=0 old_first=1 old_last=1 future_first=2 future_last=2 timer_cpu=0 publish_ns=150 grace_ns=19051240 held_ns=11064150 active_after_grace=0 error=0
- `px1-timer-rebind-20261010b/summary.txt`: [    1.418351] PX1_REBIND index=2 reload=0 old_first=1 old_last=1 future_first=2 future_last=2 timer_cpu=0 publish_ns=90 grace_ns=102007270 held_ns=97030990 active_after_grace=0 error=0
- `px1-timer-rebind-20261010b/console.log.gz`: [    2.022186] PX1_RESULT cases=0 expected_mixed_control=0 snapshot_cases=0 active=0 timer_pending=0 timer_code_ref=0 binding_code_ref=0 error=-22
- `px1-timer-rebind-20261010b/console.log.gz`: insmod: can't in[    2.039589] busybox (71) used greatest stack depth: 13688 bytes left
- `px1-timer-rebind-20261010b/console.log.gz`: sert '/probe.ko': Invalid argument

The extract contains 259 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [px1-timer-rebind-20261010b.tar.gz.001.csv](px1-timer-rebind-20261010b.tar.gz.001.csv).
