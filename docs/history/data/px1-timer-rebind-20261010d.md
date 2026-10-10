# px1-timer-rebind-20261010d

Recorded 2026-10-10 from `results/px1-timer-rebind-20261010d`. Run date 2026-10-10 (name); lane PX1; stored allocation 36,864 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/timer-callback-rebind/README.md](../../../experiments/proto/timer-callback-rebind/README.md):

> **Raw.** `results/px1-timer-rebind-20261010d/`: `console.log.gz`,
> `build.log.gz`, `compiler-qemu.txt.gz`, `commands.json`, `summary.txt` and
> `analysis.json`. Existing kernel image was read in place. Earlier `a` passed
> before explicit helper task ownership and the immediate post-grace sample;
> `b` and `c` retain the sleeping-helper watchdog failures and raw load errors.

Recorded command/input/tool observations:

- `px1-timer-rebind-20261010d/console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-timer-rebind-20261010d/summary.txt`: [    1.841121] PX1_REBIND index=0 reload=1 old_first=1 old_last=2 future_first=2 future_last=2 timer_cpu=0 publish_ns=40 grace_ns=18058730 held_ns=12135540 active_after_grace=0 error=0
- `px1-timer-rebind-20261010d/summary.txt`: [    1.874991] PX1_REBIND index=1 reload=0 old_first=1 old_last=1 future_first=2 future_last=2 timer_cpu=0 publish_ns=30 grace_ns=18796580 held_ns=11300280 active_after_grace=0 error=0
- `px1-timer-rebind-20261010d/summary.txt`: [    1.912023] PX1_REBIND index=2 reload=0 old_first=1 old_last=1 future_first=2 future_last=2 timer_cpu=0 publish_ns=40 grace_ns=20882310 held_ns=13152430 active_after_grace=0 error=0
- `px1-timer-rebind-20261010d/console.log.gz`: [    2.113954] PX1_REBIND index=7 reload=0 old_first=1 old_last=1 future_first=2 future_last=2 timer_cpu=0 publish_ns=30 grace_ns=16104440 held_ns=13708200 active_after_grace=0 error=0
- `px1-timer-rebind-20261010d/console.log.gz`: [    2.145045] PX1_REBIND index=8 reload=0 old_first=1 old_last=1 future_first=2 future_last=2 timer_cpu=0 publish_ns=50 grace_ns=20681770 held_ns=16307630 active_after_grace=0 error=0
- `px1-timer-rebind-20261010d/console.log.gz`: [    2.156891] PX1_RESULT cases=9 expected_mixed_control=1 snapshot_cases=8 active=0 timer_pending=0 timer_code_ref=0 binding_code_ref=0 error=0

The extract contains 300 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [px1-timer-rebind-20261010d.001.csv](px1-timer-rebind-20261010d.001.csv).
