# px1-mapping-copy-double-fault-20261010a

Recorded 2026-10-10 from `results/px1-mapping-copy-double-fault-20261010a`. Run date 2026-10-10 (name); workstream PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

This native KVM control copies across a mapped page boundary, then deliberately sleeps first in the next-page fault and later in recovery of the discarded prefix page. Each entered callback holds its own reader-file pin while its mapping is removed. The published experiment CSV shows original reader/layout validation at both wakes, mapping and pin lifetimes, returned copy progress and destination snapshots. With all remaining mappings removed, the second pin still retains the file; it does not restore user access. Ordinary copying zeroes its uncopied suffix, while underscored copying can retain stored bytes beyond reported progress. Timings include deliberately scheduled waits. Native code and the writer retain their owners throughout: this is no code replacement, compiled admission or general reclamation proof. The generic serial extract contains interrupted fields; the linked experiment CSV joins only the exact recorded insertions and retains the complete cases. Published [experiment analysis](../../../experiments/proto/archive/process-versions/mapping-copy-double-fault/analysis.md) and [experiment CSV](../../../experiments/proto/archive/process-versions/mapping-copy-double-fault/measurements.csv).

Recorded command/input/tool observations:

- `px1-mapping-copy-double-fault-20261010a/console.log.gz`: Booting from ROM...
[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-mapping-copy-double-fault-20261010a/console.log.gz`: PX1_ROW index=0 remove_all=0 offset=1 nozero=0 prefix=8 length=72 wait_ms=10 old_view=1 task_view=2 old_id=1 old_magic=1359020033 old_byte=33 erms=0 fsrm=0 destination_mod8=1 mid_outside_bad=0 second_outside_bad=0 final_outside_bad=0 copy_rc=0 copy_errno=0 copy_left=65 reported_copied=7 copy_ns=20444540 mid_left=4294967295 second_left=4294967295 advice_begin_ns=1703189640 advice_end_ns=1703197140 advice_ns=7500 unmap0_ioctl_ns=206290 unmap1_ioctl_ns=10198590 join_ns=10498140 cleanup_ns=21580 initial_flags=2644 initial_fault_ns=1702911460 last_flags=2580 last_fault_ns=1713315660 first_faults=2 second_faults=1 third_faults=0 done_rele
- `px1-mapping-copy-double-fault-20261010a/console.log.gz`: PX1_ROW index=1 remove_all=0 offset=1 nozero=0 prefix=32 length=96 wait_ms=10 old_view=1 task_view=2 old_id=2 old_magic=1359020034 old_byte=34 erms=0 fsrm=0 destination_mod8=1 mid_outside_bad=0 second_outside_bad=0 final_outside_bad=0 copy_rc=0 copy_errno=0 copy_left=65 reported_copied=31 copy_ns=20408140 mid_left=4294967295 second_left=4294967295 advice_begin_ns=1888382140 advice_end_ns=1888390140 advice_ns=8000 unmap0_ioctl_ns=151990 unmap1_ioctl_ns=10196780 join_ns=10222940 cleanup_ns=8140 initial_flags=2644 initial_fault_ns=1888163100 last_flags=2580 last_fault_ns=1898522570 first_faults=2 second_faults=1 third_faults=0 done_rel
- `px1-mapping-copy-double-fault-20261010a/console.log.gz`: [    2.045489] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px1-mapping-copy-double-fault-20261010a/console.log.gz`: [    2.052495] busybox (67) used greatest stack depth: 13848 bytes left
- `px1-mapping-copy-double-fault-20261010a/console.log.gz`: [    2.061780] busybox (70) used greatest stack depth: 13808 bytes left
- `px1-mapping-copy-double-fault-20261010a/summary.txt.gz`: PX1_CLIENT cases=56 status=pass
- `px1-mapping-copy-double-fault-20261010a/summary.txt.gz`: [   12.466109] PX1_RESULT created=56 freed=56 live=0 wrong_layout=0 reader_releases=56 dirty_releases=0 mappings_opened=168 mappings_closed=168 map_faults=168 map_stores=0 pages_allocated=168 pages_freed=168 gated_faults=112 timer_wakes=112 copy_calls=56 short_copies=56 unmap_calls=112 closes_during_fault=140 pin_gets=112 pin_puts=112 retry_returns=112
- `px1-mapping-copy-double-fault-20261010a/summary.txt.gz`: PX1_EXIT=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-mapping-copy-double-fault-20261010a.001.csv](px1-mapping-copy-double-fault-20261010a.001.csv), [px1-mapping-copy-double-fault-20261010a.002.csv](px1-mapping-copy-double-fault-20261010a.002.csv), [px1-mapping-copy-double-fault-20261010a.003.csv](px1-mapping-copy-double-fault-20261010a.003.csv), [px1-mapping-copy-double-fault-20261010a.004.csv](px1-mapping-copy-double-fault-20261010a.004.csv).
