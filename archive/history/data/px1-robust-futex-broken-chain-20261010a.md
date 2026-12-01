# px1-robust-futex-broken-chain-20261010a

Recorded 2026-10-10 from `results/px1-robust-futex-broken-chain-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 73,728 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/process-versions/robust-futex-broken-chain/README.md](../../../experiments/proto/archive/process-versions/robust-futex-broken-chain/README.md):

> **Raw:** compressed console/build/version logs, commands and checked analysis.
> Records parsed without repair; image read in place;
> temporary executable/initramfs removed. No batch.
> No BTF migration, PI locking, code replacement or actual storage reclamation.

Recorded command/input/tool observations:

- `px1-robust-futex-broken-chain-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-robust-futex-broken-chain-20261010a/summary.txt`: PX1_CHAIN index=0 policy=0 held=2147483723 first_before=2147483723 first_after=3221225472 second_after=3221225472 first_protection=2 bypass=0 pending_second=0 second_dead=1 manual_wake=0 change_ns=420 natural_return_ns=2877770 quiet_ns=0 repair_ns=0 reference_return_ns=91350 owner_maps_checked=1 parent_rw_checked=1 head_checked=1 owner_sleep_checked=1 reference_second_dead=1 owners_reaped=2 threads_joined=2 live_waiters=0 error=0
- `px1-robust-futex-broken-chain-20261010a/summary.txt`: PX1_CHAIN index=1 policy=0 held=2147483727 first_before=2147483727 first_after=3221225472 second_after=3221225472 first_protection=2 bypass=0 pending_second=0 second_dead=1 manual_wake=0 change_ns=390 natural_return_ns=843420 quiet_ns=0 repair_ns=0 reference_return_ns=756100 owner_maps_checked=1 parent_rw_checked=1 head_checked=1 owner_sleep_checked=1 reference_second_dead=1 owners_reaped=2 threads_joined=2 live_waiters=0 error=0
- `px1-robust-futex-broken-chain-20261010a/summary.txt`: PX1_CHAIN index=2 policy=0 held=2147483731 first_before=2147483731 first_after=3221225472 second_after=3221225472 first_protection=2 bypass=0 pending_second=0 second_dead=1 manual_wake=0 change_ns=460 natural_return_ns=920700 quiet_ns=0 repair_ns=0 reference_return_ns=3404770 owner_maps_checked=1 parent_rw_checked=1 head_checked=1 owner_sleep_checked=1 reference_second_dead=1 owners_reaped=2 threads_joined=2 live_waiters=0 error=0
- `px1-robust-futex-broken-chain-20261010a/analysis.json`: records[35].error=0
- `px1-robust-futex-broken-chain-20261010a:artifact-counts`: regular_files=6
- `px1-robust-futex-broken-chain-20261010a:artifact-counts`: member_bytes=54978

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px1-robust-futex-broken-chain-20261010a.001.csv](px1-robust-futex-broken-chain-20261010a.001.csv).
