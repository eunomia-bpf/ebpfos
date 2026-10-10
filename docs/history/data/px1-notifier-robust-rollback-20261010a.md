# px1-notifier-robust-rollback-20261010a

Recorded 2026-10-10 from `results/px1-notifier-robust-rollback-20261010a`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 notifier robust rollback 20261010a. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px1-notifier-robust-rollback-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-notifier-robust-rollback-20261010a/summary.txt`: [    2.001891] PX1_ROW index=0 kind=0 fail_at=0 local_undo=0 undo_fail_at=0 rc=32774 decoded_errno=-5 dirty=1 self_undos=0 undo_failures=0 undo_failure_rc=0 empty_head=1 errors=0 steps=1 state0=1 state1=0 state2=0 apply0=1 apply1=0 apply2=0 undo0=0 undo1=0 undo2=0 fail_state0=1 fail_state1=0 fail_state2=0 undo_fail_state0=0 undo_fail_state1=0 undo_fail_state2=0 code0=0 before0=0 after0=1 step_rc0=32774 code1=99 before1=0 after1=0 step_rc1=0 code2=99 before2=0 after2=0 step_rc2=0 code3=99 before3=0 after3=0 step_rc3=0 code4=99 before4=0 after4=0 step_rc4=0 code5=99 before5=0 after5=0 step_rc5=0 begin_ns=1620804340 end_ns=1620805050 c
- `px1-notifier-robust-rollback-20261010a/summary.txt`: [    2.018108] PX1_ROW index=1 kind=0 fail_at=0 local_undo=0 undo_fail_at=1 rc=32774 decoded_errno=-5 dirty=1 self_undos=0 undo_failures=0 undo_failure_rc=0 empty_head=1 errors=0 steps=1 state0=1 state1=0 state2=0 apply0=1 apply1=0 apply2=0 undo0=0 undo1=0 undo2=0 fail_state0=1 fail_state1=0 fail_state2=0 undo_fail_state0=0 undo_fail_state1=0 undo_fail_state2=0 code0=0 before0=0 after0=1 step_rc0=32774 code1=99 before1=0 after1=0 step_rc1=0 code2=99 before2=0 after2=0 step_rc2=0 code3=99 before3=0 after3=0 step_rc3=0 code4=99 before4=0 after4=0 step_rc4=0 code5=99 before5=0 after5=0 step_rc5=0 begin_ns=1637024560 end_ns=1637024810 c
- `px1-notifier-robust-rollback-20261010a/summary.txt`: [    2.034443] PX1_ROW index=2 kind=0 fail_at=0 local_undo=0 undo_fail_at=2 rc=32774 decoded_errno=-5 dirty=1 self_undos=0 undo_failures=0 undo_failure_rc=0 empty_head=1 errors=0 steps=1 state0=1 state1=0 state2=0 apply0=1 apply1=0 apply2=0 undo0=0 undo1=0 undo2=0 fail_state0=1 fail_state1=0 fail_state2=0 undo_fail_state0=0 undo_fail_state1=0 undo_fail_state2=0 code0=0 before0=0 after0=1 step_rc0=32774 code1=99 before1=0 after1=0 step_rc1=0 code2=99 before2=0 after2=0 step_rc2=0 code3=99 before3=0 after3=0 step_rc3=0 code4=99 before4=0 after4=0 step_rc4=0 code5=99 before5=0 after5=0 step_rc5=0 begin_ns=1653359290 end_ns=1653359560 c
- `px1-notifier-robust-rollback-20261010a/console.log.gz`: [    2.973255] PX1_ROW index=63 kind=1 fail_at=3 local_undo=1 undo_fail_at=3 rc=1 decoded_errno=0 dirty=3 self_undos=0 undo_failures=0 undo_failure_rc=0 empty_head=1 errors=0 steps=3 state0=1 state1=1 state2=1 apply0=1 apply1=1 apply2=1 undo0=0 undo1=0 undo2=0 fail_state0=0 fail_state1=0 fail_state2=0 undo_fail_state0=0 undo_fail_state1=0 undo_fail_state2=0 code0=0 before0=0 after0=1 step_rc0=1 code1=1 before1=0 after1=1 step_rc1=1 code2=2 before2=0 after2=1 step_rc2=1 code3=99 before3=0 after3=0 step_rc3=0 code4=99 before4=0 after4=0 step_rc4=0 code5=99 before5=0 after5=0 step_rc5=0 begin_ns=2592171329 end_ns=2592171499 call_ns=170
- `px1-notifier-robust-rollback-20261010a/console.log.gz`: [    2.988363] PX1_RESULT cases=64 status=pass
- `px1-notifier-robust-rollback-20261010a/console.log.gz`: [    2.989857] busybox (71) used greatest stack depth: 13488 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-notifier-robust-rollback-20261010a.001.csv](px1-notifier-robust-rollback-20261010a.001.csv).
