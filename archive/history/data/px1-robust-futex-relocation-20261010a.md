# px1-robust-futex-relocation-20261010a

Recorded 2026-10-10 from `results/px1-robust-futex-relocation-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 73,728 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/process-versions/robust-futex-relocation/README.md](../../../experiments/proto/archive/process-versions/robust-futex-relocation/README.md):

> **Evidence:** logs, identity, commands, analysis. Stack-depth notice split record 25; analysis removes that exact notice only in parsing view, checks complete records; raw/partial summary unchanged. Existing image read in place; executable/initramfs removed. No whole-image batch.

Recorded command/input/tool observations:

- `px1-robust-futex-relocation-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-robust-futex-relocation-20261010a/summary.txt`: PX1_ROBUST index=0 policy=0 owner_tid=72 held_value=2147483720 list_rebound=0 moved=0 old_after=3221225472 new_after=0 death_delivered=1 resumed_old=3221225472 resumed_owner_died=1 repair_wake=0 reference_owner_died=1 list_pending=0 head_checked=1 owner_sleep_checked=1 migration_ns=210 move_ns=0 death_return_ns=46420 quiet_ns=0 repair_ns=0 reference_return_ns=44710 owners_reaped=2 threads_joined=2 live_waiters=0 error=0
- `px1-robust-futex-relocation-20261010a/summary.txt`: PX1_ROBUST index=1 policy=0 owner_tid=76 held_value=2147483724 list_rebound=0 moved=0 old_after=3221225472 new_after=0 death_delivered=1 resumed_old=3221225472 resumed_owner_died=1 repair_wake=0 reference_owner_died=1 list_pending=0 head_checked=1 owner_sleep_checked=1 migration_ns=180 move_ns=0 death_return_ns=55210 quiet_ns=0 repair_ns=0 reference_return_ns=49990 owners_reaped=2 threads_joined=2 live_waiters=0 error=0
- `px1-robust-futex-relocation-20261010a/summary.txt`: PX1_ROBUST index=2 policy=0 owner_tid=80 held_value=2147483728 list_rebound=0 moved=0 old_after=3221225472 new_after=0 death_delivered=1 resumed_old=3221225472 resumed_owner_died=1 repair_wake=0 reference_owner_died=1 list_pending=0 head_checked=1 owner_sleep_checked=1 migration_ns=190 move_ns=0 death_return_ns=46670 quiet_ns=0 repair_ns=0 reference_return_ns=48390 owners_reaped=2 threads_joined=2 live_waiters=0 error=0
- `px1-robust-futex-relocation-20261010a/analysis.json`: rows[31].error=0
- `px1-robust-futex-relocation-20261010a:artifact-counts`: regular_files=6
- `px1-robust-futex-relocation-20261010a:artifact-counts`: member_bytes=51072

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px1-robust-futex-relocation-20261010a.001.csv](px1-robust-futex-relocation-20261010a.001.csv).
