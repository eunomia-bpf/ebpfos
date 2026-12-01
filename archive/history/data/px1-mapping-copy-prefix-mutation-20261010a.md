# px1-mapping-copy-prefix-mutation-20261010a

Recorded 2026-10-10 from `results/px1-mapping-copy-prefix-mutation-20261010a`. Run date 2026-10-10 (name); workstream PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 mapping copy prefix mutation 20261010a. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px1-mapping-copy-prefix-mutation-20261010a/console.log.gz`: Booting from ROM...
[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-mapping-copy-prefix-mutation-20261010a/summary.txt`: PX1_ROW index=0 partial=1 mutation=0 old_view=1 task_view=2 nozero=0 prefix=8 length=72 wait_ms=10 offset=0 destination_mod8=0 erms=0 fsrm=0 mid_outside_bad=0 final_outside_bad=0 old_id=1 old_magic=1359020033 old_byte=33 new_byte=129 mutations=0 mutation_prefix=0 mutation_byte=0 mutation_ioctl_ns=0 mutation_begin_ns=0 mutation_end_ns=0 source_before_old=8 source_before_new=0 source_before_guard_bad=0 source_after_old=8 source_after_new=0 source_after_guard_bad=0 source_done_old=8 source_done_new=0 source_done_guard_bad=0 post_copy_done=0 post_left=4294967295 post_outside_bad=0 post_word_0=555819297 post_word_1=555819297 post_word_2=
- `px1-mapping-copy-prefix-mutation-20261010a/summary.txt`: PX1_ROW index=2 partial=1 mutation=0 old_view=1 task_view=2 nozero=1 prefix=8 length=72 wait_ms=10 offset=0 destination_mod8=0 erms=0 fsrm=0 mid_outside_bad=0 final_outside_bad=0 old_id=3 old_magic=1359020035 old_byte=35 new_byte=131 mutations=0 mutation_prefix=0 mutation_byte=0 mutation_ioctl_ns=0 mutation_begin_ns=0 mutation_end_ns=0 source_before_old=8 source_before_new=0 source_before_guard_bad=0 source_after_old=8 source_after_new=0 source_after_guard_bad=0 source_done_old=8 source_done_new=0 source_done_guard_bad=0 post_copy_done=0 post_left=4294967295 post_outside_bad=0 post_word_0=589505315 post_word_1=589505315 post_word_2=
- `px1-mapping-copy-prefix-mutation-20261010a/summary.txt`: PX1_ROW index=1 partial=1 mutation=0 old_view=1 task_view=2 nozero=0 prefix=32 length=96 wait_ms=10 offset=0 destination_mod8=0 erms=0 fsrm=0 mid_outside_bad=0 final_outside_bad=0 old_id=2 old_magic=1359020034 old_byte=34 new_byte=130 mutations=0 mutation_prefix=0 mutation_byte=0 mutation_ioctl_ns=0 mutation_begin_ns=0 mutation_end_ns=0 source_before_old=32 source_before_new=0 source_before_guard_bad=0 source_after_old=32 source_after_new=0 source_after_guard_bad=0 source_done_old=32 source_done_new=0 source_done_guard_bad=0 post_copy_done=0 post_left=4294967295 post_outside_bad=0 post_word_0=572662306 post_word_1=572662306 post_wor
- `px1-mapping-copy-prefix-mutation-20261010a/console.log.gz`: PX1_ROW index=63 partial=1 mutation=1 old_view=1 task_view=2 nozero=1 prefix=32 length=96 wait_ms=10 offset=7 destination_mod8=7 erms=0 fsrm=0 mid_outside_bad=0 final_outside_bad=0 old_id=64 old_magic=1359020096 old_byte=96 new_byte=192 mutations=1 mutation_prefix=32 mutation_byte=192 mutation_ioctl_ns=720 mutation_begin_ns=8785829368 mutation_end_ns=8785829598 source_before_old=32 source_before_new=0 source_before_guard_bad=0 source_after_old=0 source_after_new=32 source_after_guard_bad=0 source_done_old=0 source_done_new=32 source_done_guard_bad=0 post_copy_done=0 post_left=4294967295 post_outside_bad=0 post_word_0=1616928864 post
- `px1-mapping-copy-prefix-mutation-20261010a/console.log.gz`: PX1_CLIENT cases=64 status=pass
- `px1-mapping-copy-prefix-mutation-20261010a/console.log.gz`: [    9.363960] PX1_RESULT created=64 freed=64 live=0 wrong_layout=0 reader_releases=64 dirty_releases=0 mappings_opened=192 mappings_closed=192 map_faults=128 map_stores=0 pages_allocated=192 pages_freed=192 gated_faults=64 timer_wakes=64 copy_calls=64 short_copies=64 unmap_calls=64 closes_during_fault=64 pin_gets=64 pin_puts=64 retry_returns=64 prefix_mutations=32

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The native guest control keeps a prefix of a user mapping while a gated fault causes a short copy, and compares an unchanged prefix with a prefix mutated during the wait. The [CSV](px1-mapping-copy-prefix-mutation-20261010a.001.csv) and following pages retain source-before/source-after observations, copied destination data, residual length, guard checks and resource lifetimes. The client reports passing cases and the module reports balanced final resource release. This is bounded native evidence about an interrupted copy and a mutable source mapping; it establishes neither compiled eBPF behavior nor a general snapshot guarantee.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-mapping-copy-prefix-mutation-20261010a.001.csv](px1-mapping-copy-prefix-mutation-20261010a.001.csv), [px1-mapping-copy-prefix-mutation-20261010a.002.csv](px1-mapping-copy-prefix-mutation-20261010a.002.csv), [px1-mapping-copy-prefix-mutation-20261010a.003.csv](px1-mapping-copy-prefix-mutation-20261010a.003.csv), [px1-mapping-copy-prefix-mutation-20261010a.004.csv](px1-mapping-copy-prefix-mutation-20261010a.004.csv).
