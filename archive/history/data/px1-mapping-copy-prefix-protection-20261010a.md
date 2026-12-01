# px1-mapping-copy-prefix-protection-20261010a

Recorded 2026-10-10 from `results/px1-mapping-copy-prefix-protection-20261010a`. Run date 2026-10-10 (name); workstream PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 mapping copy prefix protection 20261010a. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px1-mapping-copy-prefix-protection-20261010a/console.log.gz`: Booting from ROM...
[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-mapping-copy-prefix-protection-20261010a/summary.txt`: PX1_ROW index=0 partial=1 noaccess=0 old_view=1 task_view=2 nozero=0 prefix=8 length=72 wait_ms=10 offset=0 destination_mod8=0 erms=0 fsrm=0 mid_outside_bad=0 final_outside_bad=0 old_id=1 old_magic=1359020033 old_byte=33 protect_begin_ns=764890239 protect_end_ns=764891379 protect_ns=1140 restore_begin_ns=775469869 restore_end_ns=775473169 restore_ns=3300 restored_source_bad=0 post_copy_done=0 post_left=4294967295 post_outside_bad=0 first_map_mid_pages=1 first_map_mid_pgoff=0 first_map_mid_perms=9 third_map_mid_pages=1 third_map_mid_pgoff=2 third_map_mid_perms=9 first_map_post_pages=1 first_map_post_pgoff=0 first_map_post_perms=9 thi
- `px1-mapping-copy-prefix-protection-20261010a/summary.txt`: PX1_ROW index=1 partial=1 noaccess=0 old_view=1 task_view=2 nozero=0 prefix=32 length=96 wait_ms=10 offset=0 destination_mod8=0 erms=0 fsrm=0 mid_outside_bad=0 final_outside_bad=0 old_id=2 old_magic=1359020034 old_byte=34 protect_begin_ns=895355119 protect_end_ns=895357049 protect_ns=1930 restore_begin_ns=905610349 restore_end_ns=905611649 restore_ns=1300 restored_source_bad=0 post_copy_done=0 post_left=4294967295 post_outside_bad=0 first_map_mid_pages=1 first_map_mid_pgoff=0 first_map_mid_perms=9 third_map_mid_pages=1 third_map_mid_pgoff=2 third_map_mid_perms=9 first_map_post_pages=1 first_map_post_pgoff=0 first_map_post_perms=9 th
- `px1-mapping-copy-prefix-protection-20261010a/summary.txt`: PX1_ROW index=2 partial=1 noaccess=0 old_view=1 task_view=2 nozero=1 prefix=8 length=72 wait_ms=10 offset=0 destination_mod8=0 erms=0 fsrm=0 mid_outside_bad=0 final_outside_bad=0 old_id=3 old_magic=1359020035 old_byte=35 protect_begin_ns=1025304899 protect_end_ns=1025306419 protect_ns=1520 restore_begin_ns=1035595969 restore_end_ns=1035597229 restore_ns=1260 restored_source_bad=0 post_copy_done=0 post_left=4294967295 post_outside_bad=0 first_map_mid_pages=1 first_map_mid_pgoff=0 first_map_mid_perms=9 third_map_mid_pages=1 third_map_mid_pgoff=2 third_map_mid_perms=9 first_map_post_pages=1 first_map_post_pgoff=0 first_map_post_perms=9
- `px1-mapping-copy-prefix-protection-20261010a/console.log.gz`: PX1_ROW index=63 partial=1 noaccess=1 old_view=1 task_view=2 nozero=1 prefix=32 length=96 wait_ms=10 offset=7 destination_mod8=7 erms=0 fsrm=0 mid_outside_bad=0 final_outside_bad=0 old_id=64 old_magic=1359020096 old_byte=96 protect_begin_ns=10705383078 protect_end_ns=10705394088 protect_ns=11010 restore_begin_ns=10715940058 restore_end_ns=10715949198 restore_ns=9140 restored_source_bad=0 post_copy_done=0 post_left=4294967295 post_outside_bad=0 first_map_mid_pages=1 first_map_mid_pgoff=0 first_map_mid_perms=9 third_map_mid_pages=1 third_map_mid_pgoff=2 third_map_mid_perms=9 first_map_post_pages=1 first_map_post_pgoff=0 first_map_post
- `px1-mapping-copy-prefix-protection-20261010a/console.log.gz`: PX1_CLIENT cases=64 status=pass
- `px1-mapping-copy-prefix-protection-20261010a/console.log.gz`: [   11.213363] PX1_RESULT created=64 freed=64 live=0 wrong_layout=0 reader_releases=64 dirty_releases=0 mappings_opened=192 mappings_closed=192 map_faults=128 map_stores=0 pages_allocated=192 pages_freed=192 gated_faults=64 timer_wakes=64 copy_calls=64 short_copies=64 unmap_calls=64 closes_during_fault=64 pin_gets=64 pin_puts=64 retry_returns=64

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

This native KVM control makes a resident surviving source prefix readable or inaccessible with `mprotect` while the next-page fault sleeps. The [CSV](px1-mapping-copy-prefix-protection-20261010a.001.csv) and following pages retain permissions, residency, reported copy progress, destination history and final owner release. Removing read access can reduce recovered progress even though the original file and mapping owners remain alive; the zeroing and nonzeroing copy APIs leave different destination tails. The saved cases pass their fixture assertions. This remains bounded native x86 copy behavior, with no component replacement or compiled eBPF claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-mapping-copy-prefix-protection-20261010a.001.csv](px1-mapping-copy-prefix-protection-20261010a.001.csv), [px1-mapping-copy-prefix-protection-20261010a.002.csv](px1-mapping-copy-prefix-protection-20261010a.002.csv), [px1-mapping-copy-prefix-protection-20261010a.003.csv](px1-mapping-copy-prefix-protection-20261010a.003.csv), [px1-mapping-copy-prefix-protection-20261010a.004.csv](px1-mapping-copy-prefix-protection-20261010a.004.csv), [px1-mapping-copy-prefix-protection-20261010a.005.csv](px1-mapping-copy-prefix-protection-20261010a.005.csv).
