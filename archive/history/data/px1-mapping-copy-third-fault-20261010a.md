# px1-mapping-copy-third-fault-20261010a

Recorded 2026-10-10 from `results/px1-mapping-copy-third-fault-20261010a`. Run date 2026-10-10 (name); workstream PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

This native KVM control extends mapped-source copying across repeated sleeping faults, unmapping/rebinding and a third fault. The client compares copy_from_user and its no-tail-zeroing form with offsets, prefix lengths and mapped object versions; it records returned progress, destination snapshots, fault-time references, mapping lifetimes and cleanup. The saved client reports pass and guest exit zero, while the native module reports balanced object/page/pin cleanup. These are native carrier observations, not compiled-component replacement, BPF admission or a switching proof. Kernel notices interrupt some serial data fields; this CSV retains the original fragments rather than claiming complete reconstruction. Raw stays held until a published parsing view resolves those key-data fragments.

Recorded command/input/tool observations:

- `px1-mapping-copy-third-fault-20261010a/console.log.gz`: Booting from ROM...
[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-mapping-copy-third-fault-20261010a/summary.txt`: PX1_ROW index=1 rebind=0 offset=1 nozero=0 prefix=32 length=96 wait_ms=10 task_view=2 a_view=1 b_view=2 c_view=0 a_id=3 b_id=4 c_id=0 a_byte=35 b_byte=36 c_byte=0 a_magic=1359020035 b_magic=1359085572 c_magic=0 erms=0 fsrm=0 destination_mod8=1 copy_rc=0 copy_errno=0 copy_left=65 reported_copied=31 copy_ns=30794340 mid_left=4294967295 third_left=4294967295 outside_bad=0 advice_begin_ns=1002116620 advice_end_ns=1002127880 advice_ns=11260 map_b_begin_ns=1012402410 map_b_end_ns=1012406360 map_b_ns=3950 map_c_begin_ns=0 map_c_end_ns=0 map_c_ns=0 verify_begin_ns=0 verify_end_ns=0 source_bad=0 unmap0_ioctl_ns=205740 unmap1_ioctl_ns=1022238
- `px1-mapping-copy-third-fault-20261010a/summary.txt`: PX1_ROW index=2 rebind=0 offset=1 nozero=1 prefix=8 length=72 wait_ms=10 task_view=2 a_view=1 b_view=2 c_view=0 a_id=5 b_id=6 c_id=0 a_byte=37 b_byte=38 c_byte=0 a_magic=1359020037 b_magic=1359085574 c_magic=0 erms=0 fsrm=0 destination_mod8=1 copy_rc=0 copy_errno=0 copy_left=65 reported_copied=7 copy_ns=30585950 mid_left=4294967295 third_left=4294967295 outside_bad=0 advice_begin_ns=1248932890 advice_end_ns=1248940220 advice_ns=7330 map_b_begin_ns=1259185060 map_b_end_ns=1259188760 map_b_ns=3700 map_c_begin_ns=0 map_c_end_ns=0 map_c_ns=0 verify_begin_ns=0 verify_end_ns=0 source_bad=0 unmap0_ioctl_ns=132920 unmap1_ioctl_ns=10226420 u
- `px1-mapping-copy-third-fault-20261010a/summary.txt`: PX1_ROW index=0 rebind=0 offset=1 nozero=0 prefix=8 length=72 wait_ms=10 task_view=2 a_view=1 b_view=2 c_view=0 a_id=1 b_id=2 c_id=0 a_byte=33 b_byte=34 c_byte=0 a_magic=1359020033 b_magic=1359085570 c_magic=0 erms=0 fsrm=0 destination_mod8=1 copy_rc=0 copy_errno=0 copy_left=65 reported_copied=7 copy_ns=30636370 mid_left=4294967295 third_left=4294967295 outside_bad=0 advice_begin_ns=739518420 advice_end_ns=739526560 advice_ns=8140 map_b_begin_ns=749717910 map_b_end_ns=749720940 map_b_ns=3030 map_c_begin_ns=0 map_c_end_ns=0 map_c_ns=0 verify_begin_ns=0 verify_end_ns=0 source_bad=0 unmap0_ioctl_ns=165740 unmap1_ioctl_ns=10171120 unmap
- `px1-mapping-copy-third-fault-20261010a/console.log.gz`: d_word_17=400863[   17.576736] PX1_RESULT created=140 freed=140 live=0 wrong_layout=0 reader_releases=140 dirty_releases=0 mappings_opened=252 mappings_closed=252 map_faults=252 map_stores=0 pages_allocated=420 pages_freed=420 gated_faults=168 timer_wakes=168 copy_calls=56 short_copies=56 unmap_calls=168 closes_during_fault=224 pin_gets=168 pin_puts=168 retry_returns=168
- `px1-mapping-copy-third-fault-20261010a/console.log.gz`: 6142 rebound_word_18=4008636142 rebound_word_19=4008636142 rebound_word_20=4008636142 rebound_word_21=4008636142 rebound_word_22=4008636142 rebound_word_23=4008636142 final_word_0=2863311530 final_word_1=2863311530 final_word_2=2863311530 final_word_3=2863311530 final_word_4=2863311530 final_word_5=2863311530 final_word_6=2896997546 final_word_7=2896997548 final_word_8=4008636142 final_word_9=4008636142 final_word_10=4008636142 final_word_11=4008636142 final_word_12=4008636142 final_word_13=4008636142 final_word_14=4008636142 final_word_15=4008636142 final_word_16=4008636142 final_word_17=4008636142 final_word_18=4008636142 final_wo
- `px1-mapping-copy-third-fault-20261010a/console.log.gz`: PX1_CLIENT cases=56 status=pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-mapping-copy-third-fault-20261010a.001.csv](px1-mapping-copy-third-fault-20261010a.001.csv), [px1-mapping-copy-third-fault-20261010a.002.csv](px1-mapping-copy-third-fault-20261010a.002.csv), [px1-mapping-copy-third-fault-20261010a.003.csv](px1-mapping-copy-third-fault-20261010a.003.csv), [px1-mapping-copy-third-fault-20261010a.004.csv](px1-mapping-copy-third-fault-20261010a.004.csv), [px1-mapping-copy-third-fault-20261010a.005.csv](px1-mapping-copy-third-fault-20261010a.005.csv), [px1-mapping-copy-third-fault-20261010a.006.csv](px1-mapping-copy-third-fault-20261010a.006.csv), [px1-mapping-copy-third-fault-20261010a.007.csv](px1-mapping-copy-third-fault-20261010a.007.csv).
